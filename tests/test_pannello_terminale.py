"""Il Terminale e le Attivita' in background del pannello di Jack Code nella pagina vera, con un PC finto dietro (cartelle, programmi che restano
accesi, il filo che cade). Quello che fa il PC vero sta in test_attivita.py. Lanciare: python tests/test_pannello_terminale.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pagina_vera  # noqa: E402

SCENARI = r'''
const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { "Content-Type": "application/json" } });
S.su["/api/code/pc"] = () => J({ pc: [{ id: "p1", nome: "PC", acceso: true, versione: "24" }] });
S.su["/api/code/file"] = () => J({ file: [], cartelle: [] });
S.su["/api/code/modifiche"] = () => J({ file: [] });

// ---- il PC finto: ogni comando e' un programma nuovo, come app/attivita.py
const PC = window.PC = { n: 0, prog: {}, chieste: [], giu: "", stato: 400, ambienti: {}, cartelle: new Set(["C:\\", "C:\\prova", "C:\\prova\\sotto", "C:\\prova\\sotto\\più giù", "C:\\altra", "D:\\"]) };
const DI = { s1: "C:\\prova", s2: "C:\\altra" };
const vai = (da, x) => { // come «cd» di Windows
  const base = /^[a-z]:/i.test(x) ? "" : x.startsWith("\\") ? da.slice(0, 2) : da, pezzi = [];
  for (const p of (base + "\\" + x).split("\\").filter(Boolean)) if (p === "..") pezzi.length > 1 && pezzi.pop(); else if (p !== ".") pezzi.push(p);
  return pezzi.length > 1 ? pezzi.join("\\") : pezzi[0] + "\\";
};
const FA = { // quello che fa ogni programma: p.dice scrive, p.finisce lo chiude
  "npm run dev": (p) => { p.indirizzo = "http://localhost:3000/"; let i = 0; p.giro = setInterval(() => p.dice(`riga ${++i}\n`), 500); },
  "zitto": () => {},
  "chiede": (p) => { p.dice("Come ti chiami? "); p.legge = (t) => { p.dice(`Ciao ${t}\n`); p.finisce(0); }; },
  "$nome = 'a;b'": (p) => p.finisce(0),
  "$nome = 'a'; echo $nome": (p) => { p.dice("a\n"); p.finisce(0); },
  "sbaglia": (p) => { p.dice("male\n"); p.finisce(3); },
  "lento": (p) => { setTimeout(() => { p.dice("fatto\n"); p.finisce(0); }, 5000); },
  "muore": (p) => { p.muore = true; }, // finisce proprio mentre gli si scrive
  "installa": (p) => { setTimeout(() => { if (p.accesa) { p.dice("installato\n"); p.finisce(0); } }, 9000); }, // lavora, e non legge niente
  "cade": (p) => { setTimeout(() => { p.dice("boom\n"); p.finisce(134); }, 9000); },
  "password": (p) => { p.dice("Password: "); setTimeout(() => p.finisce(0), 9000); }, // la vuole dalla tastiera vera: quello che gli si scrive non lo legge
  "password e muore": (p) => { p.dice("Continuare? (y/n) "); p.muore = true; },
  "chiede e lavora": (p) => { p.legge = () => { p.legge = null; setTimeout(() => { p.dice("fatto\n"); p.finisce(0); }, 5000); }; },
  "lungo": (p) => { p.dice(Array.from({ length: 4000 }, (_, i) => `riga ${i + 1}\n`).join("")); p.finisce(0); },
  "enorme": (p) => { p.dice(Array.from({ length: 40000 }, (_, i) => `riga ${i + 1}\n`).join("")); p.finisce(0); },
  "dove": (p) => { p.dice(`python ${p.amb.nome || "del PC"}, porta ${p.amb.PORT || "solita"}\n`); p.finisce(0); },
  "source installa.sh": (p) => { p.dice("passo 1\n"); setTimeout(() => { if (!p.accesa) return; p.dice("passo 2\n"); p.ambiente = (PC.ambienti[p.scheda] ||= {}).nome = "dati"; p.qui = "C:\\prova\\sotto"; p.finisce(0); }, 30000); }, // prepara la scheda, con calma
  "barra": (p) => { let i = 0; p.dice("scarico\n"); p.giro = setInterval(() => { p.dice(`\r${i += 10}% ###`); if (i === 100) { p.dice("\r100%\nfatto\n"); p.finisce(0); } }, 200); },
};
function avvia(b) {
  const p = { n: ++PC.n, comando: b.comando, chat: b.chat, di: b.di || "utente", accesa: true, codice: null, fermata: false, nato: Date.now(), testo: "", indirizzo: "", dove: DI[b.progetto], passi: [...(b.passi || [])] };
  p.dice = (t) => { p.testo += t; };
  p.fa = (comando) => {
    p.legge = null;
    if (FA[comando]) FA[comando](p);
    else setTimeout(() => { p.dice(comando === "cd" ? p.dove + "\n" : comando === "dir" ? `qui ${p.dove}\n` : /^echo /.test(comando) ? comando.slice(5) + "\n" : `non conosco ${comando}\n`); p.finisce(/^(cd|dir|echo .*)$/.test(comando) ? 0 : 1); }, 80);
  };
  p.finisce = (codice) => {
    clearInterval(p.giro);
    while (!codice && !p.fermata && !PC.vecchio && p.passi.length) { // il resto della riga lo fa il PC
      const { comando, prepara } = p.passi.shift(), cd = comando.match(/^cd \/d "([^"]+)"$/), x = cd && vai(p.dove, cd[1]);
      if (!prepara) { p.fa(comando); return; }
      if (!cd) { p.amb = { ...cambia(PC.ambienti[p.scheda] ||= {}, comando) }; p.ambiente = p.amb.nome || ""; }
      else if (PC.cartelle.has(x)) p.dove = p.qui = p.cartella = x;
      else { p.dice("Impossibile trovare il percorso specificato.\n"); codice = 1; }
    }
    p.accesa = false;
    p.codice = codice;
  };
  let resto = b.comando, m;
  while ((m = resto.match(/^cd \/d "([^"]+)"(?: && |$)/))) {
    const x = vai(p.dove, m[1]);
    if (!PC.cartelle.has(x)) { p.dice("Impossibile trovare il percorso specificato.\n"); p.finisce(1); break; }
    p.dove = x;
    resto = resto.slice(m[0].length);
  }
  const sua = !PC.vecchio && b.comando.match(/^cd \/d "([a-z]:[^"]*)" && (?!cd$)(.+)$/i); // la cartella della scheda, tolta dal comando
  if (sua) Object.assign(p, { cartella: sua[1], comando: sua[2] });
  if (!PC.vecchio) p.comando = [p.comando, ...p.passi.map((x) => x.comando)].join(" && ");
  PC.prog[p.n] = p;
  if (!p.accesa) return p;
  p.amb = { ...PC.ambienti[b.scheda] };
  p.scheda = b.scheda;
  p.ambiente = PC.ambienti[b.scheda]?.nome;
  while (PC.vecchio && (m = resto.match(/^([^&]+?) && /))) { cambia(p.amb, m[1]); resto = resto.slice(m[0].length); }
  if (b.prepara && !FA[resto]) { p.passi.unshift({ comando: resto, prepara: true }); p.finisce(0); } else p.fa(resto);
  return p;
}
const cambia = (amb, riga) => { const m = riga.match(/^set (\w+)=(.*)$/); if (m) amb[m[1]] = m[2]; else if (/activate/.test(riga)) amb.nome = riga === "deactivate" ? "" : ".venv"; return amb; };
const scheda = (p) => ({ n: p.n, comando: p.comando, cartella: p.cartella, ...(!PC.vecchio && { scheda: p.scheda, ambiente: p.ambiente ?? null, qui: p.qui || "", passi: p.passi.length }), di: p.di, accesa: p.accesa, codice: p.codice, fermata: p.fermata, secondi: Math.round((Date.now() - p.nato) / 1000), ultima: "", indirizzo: p.indirizzo });
S.su["/api/code/editor"] = async (init) => {
  const b = JSON.parse(init.body);
  if (!b.azione.startsWith("attivita_")) return J({ ok: true, voci: [], file: [], testo: "" });
  PC.chieste.push(b);
  await pausa(20);
  if (PC.senzaRete) throw new TypeError("Failed to fetch");
  if (PC.giu) return J({ error: PC.giu }, PC.stato);
  if (b.azione === "attivita_elenco") return J({ ok: true, attivita: Object.values(PC.prog).filter((p) => p.chat === b.chat).map(scheda) });
  const sua = b.azione === "attivita_avvia" && b.comando.match(/^cd \/d "([a-z]:[^"]*)" && (?!cd$)/i)?.[1];
  if (sua && !PC.cartelle.has(sua)) return J({ error: `La cartella ${sua} non c'è più: adesso sei in quella della sessione.` }, 400);
  if (b.azione === "attivita_avvia" && !PC.vecchio) {
    if (b.pronta && !PC.ambienti[b.scheda]) return J({ error: "Jack sul PC è ripartito e ha perso quello che avevi attivato in questa scheda: attivalo di nuovo, poi ripeti il comando." }, 400);
    const male = /manca/.test(b.comando), solo = b.comando.replace(/^cd \/d "[^"]*" && /, "");
    if (b.prepara && !FA[solo] && !b.passi.length) {
      const amb = male ? PC.ambienti[b.scheda] : cambia(PC.ambienti[b.scheda] ||= {}, solo);
      return J({ ok: true, n: 0, accesa: false, codice: Number(male), testo: male ? "Impossibile trovare il percorso specificato.\n" : "", scheda: b.scheda, ambiente: amb ? amb.nome || "" : null, qui: "", passi: 0 });
    }
  }
  if (b.azione === "attivita_avvia") { const p = avvia(b); return J({ ok: true, ...scheda(p), testo: p.testo, da: 0, a: p.testo.length }); }
  const p = PC.prog[b.numero];
  if (!p || p.chat !== b.chat) return J({ error: "Quell'attività non c'è più." }, 400);
  if (b.azione === "attivita_ferma") { if (p.accesa) { p.fermata = true; p.finisce(1); } return J({ ok: true, ...scheda(p) }); }
  if (b.azione === "attivita_scrivi") { if (p.muore) p.finisce(0); if (!p.accesa) return J({ error: "Quel programma è già finito." }, 400); if (p.legge) p.legge(b.testo); else p.non_lette = (p.non_lette || 0) + 1; return J({ ok: true }); }
  for (const fine = Date.now() + b.attesa * 1000; (p.testo.length === b.da || (PC.vecchio && p.testo.length < b.da)) && p.accesa && Date.now() < fine && !PC.giu;) await pausa(50);
  if (PC.giu) return J({ error: PC.giu }, PC.stato);
  const tutto = p.testo.length, da = Math.max(Math.min(b.da || 0, tutto), b.coda || PC.vecchio ? tutto - 24000 : 0), testo = p.testo.slice(da, da + 24000); // un Jack di prima manda sempre e solo le ultime
  return J({ ok: true, ...scheda(p), testo, da, a: da + testo.length, ...(!PC.vecchio && { resta: tutto - da - testo.length, non_lette: p.accesa ? 0 : p.non_lette || 0 }) });
};
const chieste = (azione) => PC.chieste.filter((b) => b.azione === "attivita_" + azione);

// ---- la pagina
await finche(() => document.body.classList.contains("code-home") && S.mandate !== null, 5000);
await pausa(1500);
uno("#novita")?.remove();
document.documentElement.dataset.animazioni = "off";
const pan = uno("#pannello-pc"), campoT = pan.querySelector(".pt-riga input"), uscita = pan.querySelector(".pt-uscita"), stop = pan.querySelector(".pt-stop"), segno = pan.querySelector(".pt-riga span");
const entra = async (id, chat) => { conversazioneAttivaId = chat; window.dispatchEvent(new CustomEvent("jack-progetto", { detail: { id, nome: id, luogo: { pc: "p1", pc_nome: "PC", cartella: DI[id], tipo: "cartella" } } })); renderizzaConversazioni(); await pausa(150); };
const apri = async (v) => { // dal menu delle sezioni, come chi usa Jack
  if (pan.hidden || !pan.querySelector(`.selezionato [data-vista="${v}"]`)) {
    uno("#btn-pannello-pc").click();
    await finche(() => uno("#menu-contestuale .voce-menu"));
    tutti("#menu-contestuale .voce-menu").find((b) => b.textContent.trim() === { terminale: "Terminale", attivita: "Attività in background", anteprima: "Browser" }[v]).click();
  }
  await pausa(150);
};
const scrivi = (t) => { campoT.value = t; pan.querySelector(".pt-riga").requestSubmit(); };
const scritto = () => uscita.textContent, quante = (s, che = scritto()) => che.split(s).length - 1;
const libero = async () => { await pausa(100); return finche(() => stop.hidden, 15000); };
const righe = () => [...scritto().matchAll(/riga (\d+)\n/g)].map((m) => Number(m[1]));
const difila = (v) => v.length > 0 && v.every((n, i) => n === v[0] + i);
const schedeT = () => [...pan.querySelectorAll(".pt-scheda")];
const voceA = (n) => [...pan.querySelectorAll(".pa-voce")].find((x) => x.querySelector(".pa-nome").textContent === PC.prog[n].comando);
const tasto = (n, tip) => [...(voceA(n)?.querySelectorAll(".pa-azioni button") || [])].find((x) => x.dataset.tip === tip);
const comandi = () => chieste("avvia").map((b) => b.comando);

// ---- dalla schermata iniziale: il primo comando fa nascere la sessione, e quello dopo la aspetta
DI.s0 = "C:\\prova";
const appenaNata = { id: "s0", name: "nuova", tipo: "codice", code: "sessione", luogo: { pc: "p1", pc_nome: "PC", cartella: DI.s0, tipo: "sessione" } };
let chatNate = 0;
S.su["/api/code/sessioni"] = async () => { await pausa(400); return J(appenaNata); };
S.su["/api/conversations"] = async (init) => {
  if (init?.method !== "POST") return J({ conversations: S.elenco, projects: [appenaNata] });
  await pausa(200);
  if (chatNate++ < 6) return J({ error: "Non è andata: riprova." }, 500);
  S.elenco.unshift({ id: "Z", title: "Nuova chat", project_id: "s0", updated_at: new Date().toISOString() });
  return J(S.elenco[0]);
};
await apri("terminale");
campoT.focus();
for (const [t, nome] of [["set API_KEY=abc123", "Terminale"], ["cd sito && set API_KEY=abc123 && npm run dev", "npm run"], ["mysql -u lia -pabc123", "mysql"], ["API_KEY=abc123 node app.js", "Terminale"], ["git clone https://lia:abc123@esempio.it/x", "git clone"]]) {
  scrivi(t);
  await finche(() => campoT.value === t);
  ver(S.dette("/api/code/sessioni").at(-1).testo === nome, `la sessione che nasce da «${t}» non si chiama con la chiave`, S.dette("/api/code/sessioni").at(-1).testo);
}
scrivi("cd sotto");
ver(await finche(() => campoT.value) && campoT.value === "cd sotto" && document.activeElement === campoT && !PC.chieste.some((b) => b.azione === "attivita_avvia"), "la sessione non nasce: il comando torna nel campo, pronto da ripetere", [campoT.value, document.activeElement?.id]);
scrivi(campoT.value);
await pausa(100);
scrivi("dir");
ver(await finche(() => scritto().includes("qui C:\\prova\\sotto\n")) && PC.chieste.filter((b) => b.azione === "attivita_avvia").every((b) => b.chat === "Z" && b.progetto === "s0") && schedeT().length === 1, "dalla schermata iniziale: due comandi scritti di fila partono nella sessione appena nata, nella stessa scheda", [scritto(), schedeT().length]);
ver(document.activeElement === campoT, "e il cursore resta nel Terminale", document.activeElement?.id);
await libero();
delete S.su["/api/conversations"];
conversazioneAttivaId = "A"; // fuori dalla sessione appena nata: da qui in poi le sessioni le cambia «entra»
renderizzaConversazioni();
PC.n = 0; PC.prog = {};
await entra("s1", "A");
await apri("terminale");

// ---- il filo col PC cade: il programma e' ancora acceso
scrivi("npm run dev");
await finche(() => righe().length > 2);
PC.giu = "PC non è collegato: deve essere acceso con Jack aperto.";
await pausa(500);
PC.giu = "";
await pausa(5000);
ver(!stop.hidden && righe().length > 5 && !uscita.querySelector(".errore, .info"), "un attimo senza collegamento non si vede nemmeno", scritto());
PC.giu = "PC non è collegato: deve essere acceso con Jack aperto.";
await pausa(20000);
ver(!stop.hidden && quante("Riprovo da solo") === 1 && scritto().includes("PC non è collegato"), "senza collegamento lo dice una volta, e «Ferma» resta", scritto());
const durante = chieste("leggi").length;
await pausa(20000);
ver(chieste("leggi").length - durante <= 2, "e riprova sempre piu' di rado", chieste("leggi").length - durante);
PC.giu = "";
ver(await finche(() => righe().at(-1) > 90, 40000) && difila(righe()), "tornato il collegamento le scritte riprendono da dov'erano", righe());
ver(!stop.hidden && scritto().includes("Ricollegato."), "e lo dice", scritto().slice(-200));
PC.stato = 502; PC.giu = " ";
await pausa(8000);
PC.stato = 400; PC.giu = "";
const primaDi = righe().at(-1);
ver(await finche(() => righe().at(-1) > primaDi + 5, 40000) && difila(righe()) && !stop.hidden, "lo stesso se e' il server a ripartire");
const interaT = S.su["/api/code/editor"];
let interrotte = 0;
S.su["/api/code/editor"] = async (init) => { // la risposta comincia, e il filo cade prima della fine
  const r = await interaT(init);
  if (JSON.parse(init.body).azione !== "attivita_leggi" || interrotte > 1) return r;
  interrotte++;
  return { ok: true, status: 200, json: async () => { throw new TypeError("network error"); } };
};
await finche(() => interrotte === 2, 20000);
const aMeta = righe().at(-1);
ver(await finche(() => righe().at(-1) > aMeta + 5, 20000) && difila(righe()) && !stop.hidden, "una risposta interrotta a meta' non ferma la lettura", [interrotte, righe().slice(-3)]);
S.su["/api/code/editor"] = interaT;
PC.prog[1].comando = "altro"; // Jack sul PC e' ripartito: i numeri ricominciano e l'1 adesso e' un altro programma
PC.prog[1].testo += "roba d'altri\n";
ver(await finche(() => stop.hidden) && !scritto().includes("roba d'altri"), "un altro programma con lo stesso numero non si attacca alla scheda", scritto().slice(-200));
PC.prog[1].finisce(0);
scrivi("zitto");
await finche(() => !stop.hidden);
delete PC.prog[2];
ver(await finche(() => stop.hidden, 20000) && scritto().includes("non c'è più"), "un programma che non c'e' piu': finito", scritto().slice(-200));
PC.senzaRete = true;
scrivi("dir");
ver(await finche(() => scritto().endsWith("› dirConnessione assente: riprova.")) && stop.hidden, "un comando senza rete: lo dice", scritto().slice(-100));
PC.senzaRete = false;

// ---- «Vedi le scritte» e la x
const diJack = avvia({ comando: "npm run dev", chat: "A", progetto: "s1", di: "jack" });
await apri("attivita");
await finche(() => tasto(diJack.n, "Vedi le scritte"));
tasto(diJack.n, "Vedi le scritte").click();
ver(await finche(() => schedeT().length === 2 && righe().length > 1), "«Vedi le scritte»: la sua scheda", schedeT().length);
schedeT()[1].querySelector("i").click();
await pausa(300);
ver(diJack.accesa && schedeT().length === 1, "chiusa la scheda, il programma di Jack resta acceso");
await apri("attivita");
await finche(() => tasto(diJack.n, "Vedi le scritte"));
tasto(diJack.n, "Vedi le scritte").click();
await finche(() => schedeT().length === 2);
diJack.finisce(0);
await libero();
scrivi("zitto");
await finche(() => !stop.hidden);
const mio = PC.prog[PC.n];
schedeT()[1].querySelector("i").click();
ver(await finche(() => !mio.accesa), "ma uno tuo, acceso li' dopo, si spegne con la sua scheda");
scrivi("zitto");
await finche(() => !stop.hidden);
await apri("attivita");
await finche(() => tasto(PC.n, "Vedi le scritte"));
tasto(PC.n, "Vedi le scritte").click();
await pausa(300);
ver(schedeT().length === 1 && !stop.hidden, "un programma tuo riapre la sua scheda, senza farne un'altra", schedeT().length);
stop.click();
ver(await libero() && scritto().includes("Fermato."), "e «Ferma» lo ferma");
// Jack sul PC riparte e i numeri ricominciano: quello di prima e quello di adesso hanno lo stesso
const riparte = (n) => { PC.n = n - 1; delete PC.prog[n]; };
const diPrima = avvia({ comando: "zitto", chat: "A", progetto: "s1", di: "jack" });
diPrima.dice("x".repeat(5000) + "\n");
const guarda = async (n) => { await apri("attivita"); await finche(() => tasto(n, "Vedi le scritte"), 4000); tasto(n, "Vedi le scritte").click(); await pausa(1500); };
await guarda(diPrima.n);
riparte(diPrima.n);
const diAdesso = avvia({ comando: "zitto", chat: "A", progetto: "s1", di: "jack" });
diAdesso.dice("ciao\n");
await finche(() => stop.hidden, 20000);
await guarda(diAdesso.n);
ver(diAdesso.n === diPrima.n && !stop.hidden && scritto() === "ciao\n", "un programma nuovo col numero di uno di prima: «Vedi le scritte» mostra le sue", [diAdesso.n, diPrima.n, scritto().slice(-60)]);
diAdesso.finisce(0);
await libero();
riparte(diAdesso.n);
scrivi("zitto");
await finche(() => !stop.hidden);
const mioDopo = PC.prog[PC.n];
schedeT().at(-1).querySelector("i").click();
ver(mioDopo.n === diAdesso.n && await finche(() => !mioDopo.accesa, 2000), "e la x spegne il tuo, anche se ha il numero di quello di Jack che stavi guardando li'", [mioDopo.n, diAdesso.n]);
while (schedeT().length > 1) schedeT().at(-1).querySelector("i").click();

// ---- un'altra sessione e ritorno
await entra("s2", "B");
await entra("s1", "C");
scrivi("cd sotto");
await finche(() => segno.textContent === "sotto ›");
scrivi("sbaglia");
await finche(() => scritto().includes("codice 3"));
pan.querySelector(".pt-schede > .icona-azione").click();
scrivi("npm run dev");
await finche(() => righe().length > 2);
await entra("s2", "B");
ver(schedeT().length === 1 && !scritto() && stop.hidden && segno.textContent.trim() === "›", "un'altra sessione ha il suo Terminale, pulito", scritto());
scrivi("echo altrove");
await finche(() => scritto().includes("altrove\n"));
await pausa(3000);
await entra("s1", "C");
ver(schedeT().length === 2 && !stop.hidden && righe().length > 2 && !scritto().includes("altrove"), "tornando si ritrovano le schede, le scritte e «Ferma»", [schedeT().length, scritto()]);
const fin = righe().at(-1);
ver(await finche(() => righe().at(-1) > fin + 3) && difila(righe()), "e il programma ricomincia a scrivere da dov'era, senza doppioni", righe());
schedeT()[0].click();
campoT.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowUp", bubbles: true }));
ver(scritto().includes("male\n") && segno.textContent === "sotto ›" && campoT.value === "sbaglia", "anche nell'altra scheda: scritte, cartella e comandi di prima", [segno.textContent, campoT.value]);
campoT.value = "";
scrivi("zitto");
await finche(() => !stop.hidden);
for (let i = 3; i < 13; i++) { DI["s" + i] = "C:\\altra"; await entra("s" + i, "X" + i); scrivi("echo passo"); await finche(() => scritto().includes("passo\n")); }
const accesi = () => Object.values(PC.prog).filter((p) => p.chat === "C" && p.accesa).length;
await entra("s1", "C"); // la pagina non ce l'ha piu', come dopo averla ricaricata
ver(accesi() === 2 && await finche(() => schedeT().length === 2) && scritto() === "› zitto" && segno.textContent === "›" && !stop.hidden, "dopo tanto (o ricaricando) i programmi accesi ritrovano la loro scheda, col comando in cima", [accesi(), schedeT().length, scritto()]);
schedeT()[0].click();
ver(await finche(() => righe().length > 5) && difila(righe()) && scritto().startsWith("› npm run dev"), "una per programma, con le sue scritte", scritto().slice(0, 200));
schedeT()[0].querySelector("i").click();
ver(await finche(() => accesi() === 1), "e la x lo spegne, come prima");
stop.click();
await libero();
ver(segno.textContent === "sotto ›", "fermato, si e' ancora nella sua cartella", segno.textContent);
scrivi("zitto");
await finche(() => !stop.hidden);
await apri("attivita");
await pausa(4000);
await apri("terminale");
ver(schedeT().length === 1, "una scheda chiusa non torna", schedeT().length);
stop.click();
await libero();
scrivi("cls");
await finche(() => !scritto());
await entra("s2", "B");
await entra("s1", "C");
campoT.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowUp", bubbles: true }));
ver(segno.textContent === "sotto ›" && campoT.value === "cls" && !scritto(), "svuotata con «cls», la scheda si ritrova con la sua cartella e i comandi di prima", [segno.textContent, campoT.value]);
campoT.value = "";
PC.vecchio = true;
scrivi("zitto");
await finche(() => !stop.hidden);
PC.vecchio = false;
for (let i = 3; i < 13; i++) { await entra("s" + i, "X" + i); scrivi("echo passo"); await pausa(300); }
campoT.value = "gi";
await entra("s1", "C");
ver(await finche(() => schedeT().length === 2), "se intanto stai scrivendo un comando", schedeT().length);
await pausa(200);
ver(stop.hidden && !scritto() && schedeT()[1].classList.contains("accesa"), "la scheda davanti resta la tua", scritto());
campoT.value = "";
schedeT()[1].click();
ver(scritto() === "› zitto", "anche acceso da un Jack di prima", scritto());
stop.click();
await libero();
ver(segno.textContent === "sotto ›", "e resta nella sua cartella", segno.textContent);
await entra("s1", null);
await entra("s1", "N"); // la chat nasce adesso
scrivi("zitto");
await finche(() => !stop.hidden);
ver(PC.prog[PC.n].chat === "N", "un comando dopo che la chat e' nata sta fra le sue attivita'", PC.prog[PC.n].chat);
stop.click();
await libero();

// ---- cambiare cartella
await entra("s1", "D");
const dopo = async (t) => { const prima = comandi().length; scrivi(t); await finche(() => comandi().length > prima, 1000); await pausa(300); await libero(); return comandi().slice(prima); };
await dopo("cd sotto && npm run dev & rem");
await dopo("cd sotto || dir");
ver(segno.textContent === " ›" && comandi().at(-1) === "cd sotto || dir", "con altri segni in mezzo decide la shell", comandi().slice(-2));
scrivi("cd sotto && npm run dev");
ver(await finche(() => !stop.hidden && righe().length > 1) && PC.prog[PC.n].dove === "C:\\prova\\sotto", "«cd sotto && npm run dev» parte nella cartella giusta", scritto().slice(-200));
ver(quante("cd sotto && npm run dev\n") + quante("cd sotto && npm run devriga") <= 1 && uscita.lastElementChild.previousElementSibling.previousElementSibling.textContent === "› cd sotto && npm run dev", "e a schermo resta la riga scritta");
stop.click();
await libero();
ver(segno.textContent === "sotto ›", "fermato, la scheda resta li' come in un terminale", segno.textContent);
for (const [t, qua] of [["cd..", "prova ›"], ["cd sotto\\più giù", "più giù ›"], ["cd ..\\..", "prova ›"], ["cd\\", "C: ›"], ["cd/d C:\\prova\\sotto", "sotto ›"], ["D:", "D: ›"], ["cd C:\\altra", "altra ›"], ['cd "C:\\prova\\sotto"', "sotto ›"]]) {
  await dopo(t);
  ver(segno.textContent === qua, `«${t}» cambia cartella`, segno.textContent);
}
// scritto come in PowerShell riusciva in silenzio, e il comando dopo lavorava nella cartella di prima
await dopo("cd ..");
for (const [t, qua] of [["Set-Location sotto", "C:\\prova\\sotto"], ["set-location -Path ..", "C:\\prova"], ["Push-Location sotto", "C:\\prova\\sotto"], ["pushd 'più giù'", "C:\\prova\\sotto\\più giù"], ["Pop-Location", "C:\\prova\\sotto"], ["popd", "C:\\prova"],
  ["chdir sotto && dir", "C:\\prova\\sotto"], ["Set-Location -LiteralPath 'C:\\prova\\sotto\\più giù'", "C:\\prova\\sotto\\più giù"], ["Set-Location \"C:\\prova\\sotto\"", "C:\\prova\\sotto"]]) {
  await dopo(t);
  await dopo("dir");
  ver(scritto().endsWith(`qui ${qua}\n`), `«${t}» cambia cartella anche ai comandi dopo`, scritto().slice(-90));
}
ver((await dopo("Set-Location $HOME\\sito")).at(-1) === 'cd /d "%USERPROFILE%\\sito" && cd' && (await dopo('cd "$env:APPDATA\\x"')).at(-1) === 'cd /d "%APPDATA%\\x" && cd', "anche con «$HOME» e «$env:…»", comandi().slice(-2));
ver((await dopo("dir && pushd .. && dir && popd")).join() === 'cd /d "C:\\prova\\sotto" && dir && pushd .. && dir && popd' && segno.textContent === "sotto ›", "una riga che va e torna la fa tutta la shell", comandi().at(-1));
await dopo("$nome = 'a;b'");
ver(scritto().endsWith("con «;» in mezzo.") && quante("Vale solo per questa riga") === 1, "«$nome = …» da solo: dice che vale solo li'", scritto().slice(-120));
await dopo("$nome = 'a'; echo $nome");
ver(quante("Vale solo per questa riga") === 1, "insieme al comando che lo usa no", scritto().slice(-120));
const nSbaglio = comandi().length;
await dopo("cd nonce && dir");
ver(comandi().length === nSbaglio + 1 && scritto().includes("Impossibile trovare il percorso") && segno.textContent === "sotto ›", "se la cartella non c'e' il resto non parte", comandi().slice(nSbaglio));
const fatti = await dopo("echo a && cd .. && dir");
ver(fatti.join("|") === 'cd /d "C:\\prova\\sotto" && echo a' && segno.textContent === "prova ›" && scritto().endsWith("a\nqui C:\\prova\n"), "anche un cd in mezzo alla riga resta nella scheda, e la riga il PC la riceve tutta insieme", [fatti, segno.textContent, scritto().slice(-60)]);
const fatti2 = await dopo("echo a && cd nonce && dir && cd sotto");
ver(fatti2.length === 1 && segno.textContent === "prova ›" && scritto().endsWith("a\nImpossibile trovare il percorso specificato.\nFinito con codice 1."), "e dove sbaglia si ferma", scritto().slice(-120));
await dopo("cd sotto && dir");
PC.vecchio = true;
const vecchi = await dopo("echo a && cd .. && echo b && echo c");
PC.vecchio = false;
ver(vecchi.join("|") === 'cd /d "C:\\prova\\sotto" && echo a|cd /d "C:\\prova\\sotto" && cd /d ".." && cd|cd /d "C:\\prova" && echo b && echo c' && segno.textContent === "prova ›", "con un Jack di prima sul PC un passo alla volta, dalla pagina", vecchi);
ver((await dopo('echo "a && cd sotto"')).length === 1 && segno.textContent === "prova ›", "fra virgolette non divide niente");
await dopo("cd sotto");
PC.cartelle.delete("C:\\prova\\sotto");
await dopo("dir");
ver(segno.textContent === " ›" && scritto().includes("non c'è più: adesso sei in quella della sessione"), "la cartella e' stata cancellata: lo dice e torna in quella della sessione", scritto().slice(-120));
await dopo("dir");
ver(scritto().endsWith("qui C:\\prova\n"), "e da li' si lavora", scritto().slice(-60));
PC.cartelle.add("C:\\prova\\sotto");
DI.m1 = "/Users/prova/sito";
await entra("m1", "M");
const mac = [];
for (const t of ["cd ~/progetto", "cd my dir", "cd x; ls", "cd", "cd a\\ b && npm start", "ls -la"]) mac.push(...await dopo(t));
ver(mac.join("|") === 'cd ~/progetto && pwd|cd "my dir" && pwd|cd x; ls|cd ~ && pwd|cd a\\ b && pwd|ls -la', "su Mac e Linux «~» e gli spazi li capisce la shell", mac);

// ---- righe scritte di fila
await entra("s1", "E");
for (const t of ["echo uno", "cd sotto", "dir", "echo due"]) scrivi(t);
ver(pan.querySelector(".pt-fila").textContent === "cd sottodirecho due", "le righe che aspettano si vedono subito, in fondo", pan.querySelector(".pt-fila").textContent);
ver(await finche(() => scritto().endsWith("due\n") && stop.hidden) && scritto() === "› echo unouno\n› cd sotto› dirqui C:\\prova\\sotto\n› echo duedue\n", "quattro comandi scritti in fretta: tutti, in ordine e nella cartella giusta", scritto());
const passate = [];
for (let i = 0; i < 5; i++) { campoT.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowUp", bubbles: true })); passate.push(campoT.value); }
ver(passate.join("|") === "echo due|dir|cd sotto|echo uno|echo uno", "e restano fra i comandi di prima", passate);
campoT.value = "";
scrivi("chiede");
await pausa(300);
scrivi("Anna");
ver(await finche(() => scritto().endsWith("Ciao Anna\n") && stop.hidden), "la risposta scritta subito arriva al programma che la chiede", scritto());
campoT.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowUp", bubbles: true }));
ver(campoT.value === "chiede", "e non finisce fra i comandi", campoT.value);
campoT.value = "";
scrivi("npm run dev");
await pausa(300);
scrivi("echo mai");
await pausa(300);
stop.click();
await libero();
await pausa(3000);
ver(!comandi().some((c) => c.includes("mai")) && !pan.querySelector(".pt-fila").textContent, "«Ferma» ferma anche quello che aspettava", comandi().slice(-2));
// il PC ci mette un po' a fermarlo, e il programma a morire: la riga scritta intanto e' il comando dopo
const subitoT = S.su["/api/code/editor"];
S.su["/api/code/editor"] = async (init) => {
  const b = JSON.parse(init.body), p = PC.prog[b.numero];
  if (b.azione !== "attivita_ferma" || !p.accesa) return subitoT(init);
  PC.chieste.push(b);
  await pausa(700);
  if (PC.nonFerma) return J({ error: "PC non ha risposto in tempo." }, 400);
  setTimeout(() => { p.fermata = true; p.finisce(1); }, 700);
  return J({ ok: true, ...scheda(p) });
};
scrivi("zitto");
await pausa(3000);
stop.click();
await pausa(100);
scrivi("dir");
await pausa(1000);
scrivi("echo ecco");
ver(await finche(() => scritto().endsWith("ecco\n") && stop.hidden) && /Fermato\.› dirqui [^\n]+\n› echo eccoecco\n$/.test(scritto()), "quello che scrivi subito dopo «Ferma» parte appena si e' fermato", scritto().slice(-120));
PC.nonFerma = true;
scrivi("chiede");
await pausa(3000);
stop.click();
await pausa(100);
scrivi("Anna");
ver(await finche(() => scritto().endsWith("Ciao Anna\n") && stop.hidden), "se non si riesce a fermarlo e' ancora una risposta per lui", scritto().slice(-80));
PC.nonFerma = false;
S.su["/api/code/editor"] = subitoT;
scrivi("lento && cd .. && dir");
await pausa(500);
await entra("s2", "B");
await pausa(8000);
ver(PC.prog[PC.n].testo === "fatto\nqui C:\\prova\n" && !PC.prog[PC.n].accesa, "una riga in piu' passi va avanti anche se guardi un'altra sessione", PC.prog[PC.n].testo);
await entra("s1", "E");
ver(await finche(() => scritto().endsWith("fatto\nqui C:\\prova\n") && stop.hidden) && segno.textContent === "prova ›", "e tornando c'e' tutto", scritto().slice(-100));
scrivi("cd sotto");
await finche(() => segno.textContent === "sotto ›");
scrivi("lento && cd .. && set PORT=4000 && dove");
await finche(() => !stop.hidden);
PC.senzaRete = true; // la pagina non c'e' piu'
await pausa(8000);
ver(PC.prog[PC.n].testo === "fatto\npython del PC, porta 4000\n" && !PC.prog[PC.n].accesa, "se la pagina si chiude o si ricarica la riga arriva in fondo lo stesso", PC.prog[PC.n].testo);
PC.senzaRete = false;
ver(await finche(() => stop.hidden, 40000) && segno.textContent === "prova ›", "e chi torna trova com'e' finita, nella cartella giusta", [segno.textContent, scritto().slice(-160)]);
scrivi("installa && cd sotto && dir");
await pausa(3000);
stop.click();
await libero();
await pausa(8000);
ver(PC.prog[PC.n].fermata && !PC.prog[PC.n].testo && segno.textContent === "prova ›", "«Ferma» ferma tutta la riga", [PC.prog[PC.n].testo, segno.textContent]);
scrivi("muore");
await pausa(3000);
scrivi("echo dopo");
ver(await finche(() => scritto().endsWith("dopo\n") && stop.hidden) && quante("echo dopo") === 1, "scritto mentre il programma finisce: non si perde, parte come comando", scritto().slice(-100));
const mentre = async (programma, ...righe) => { const da = comandi().length; scrivi(programma); await pausa(3000); for (const r of righe) scrivi(r); await pausa(500); return da; };
const una = await mentre("installa", "cd sotto", "dir"), aspettava = PannelloCode.aspetta();
await apri("attivita");
await finche(() => comandi().length === una + 3, 15000);
await apri("terminale");
ver(await finche(() => scritto().endsWith("installato\n› cd sotto› dirqui C:\\prova\\sotto\n") && stop.hidden), "scritti mentre un programma lavora, e lui non li legge: sono i comandi dopo, anche se intanto guardi altro", scritto().slice(-120));
campoT.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowUp", bubbles: true }));
ver(campoT.value === "dir", "e restano fra i comandi di prima", campoT.value);
PC.vecchio = true;
scrivi("lento && cd .. && cd sotto");
await pausa(2500);
const aPassi = PannelloCode.aspetta();
ver(aspettava && aPassi && await finche(() => !PannelloCode.aspetta() && segno.textContent === "sotto ›", 9000), "finche' c'e' una riga che deve ancora partire la pagina sa che non puo' ricaricarsi da sola", [aspettava, aPassi, PannelloCode.aspetta(), segno.textContent]);
PC.vecchio = false;
campoT.value = "";
const due = await mentre("chiede e lavora", "Anna", "dir");
ver(await finche(() => scritto().endsWith("fatto\n› dirqui C:\\prova\\sotto\n") && stop.hidden) && comandi().length === due + 2, "quello che ha letto resta una risposta", comandi().slice(due));
// quello che non ha letto non diventa un comando se il programma e' caduto, se sono passate ore, o se era una risposta
const cinque = await mentre("cade", "git checkout .", "dir");
ver(await finche(() => stop.hidden, 15000) && comandi().length === cinque + 1 && campoT.value === "git checkout . && dir", "un programma che cade: le righe che non ha letto non partono, e tornano nel campo", [comandi().slice(cinque), campoT.value]);
campoT.value = "";
campoT.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowUp", bubbles: true }));
ver(campoT.value === "cade", "e non finiscono fra i comandi di prima", campoT.value);
campoT.value = "";
const sei = await mentre("zitto", "git checkout .");
await pausa(3 * 3600000);
ver(!PannelloCode.aspetta(), "una riga di ore fa non la ferma piu'");
PC.prog[PC.n].finisce(0);
ver(await finche(() => stop.hidden, 15000) && comandi().length === sei + 1 && campoT.value === "git checkout .", "nemmeno quelle di ore fa", [comandi().slice(sei), campoT.value]);
campoT.value = "";
const sette = await mentre("password", "segreta", "segreta");
await finche(() => stop.hidden, 15000);
await pausa(300);
const otto = await mentre("password e muore", "y");
await finche(() => stop.hidden, 15000);
await pausa(300);
ver(comandi().slice(sette).join() === [...comandi().slice(sette, sette + 1), ...comandi().slice(otto, otto + 1)].join() && !campoT.value, "e una risposta («Password:») non diventa mai un comando", [comandi().slice(sette), campoT.value]);
const ripreso = avvia({ comando: "zitto", chat: "E", progetto: "s1" });
ripreso.non_lette = 2; // scritte prima di ricaricare la pagina: qui non si sa piu' quali erano
await guarda(ripreso.n);
ripreso.finisce(0);
scrivi("dir");
ver(await finche(() => /dirqui [^\n]+\n$/.test(scritto()) && stop.hidden), "righe mai lette di cui la pagina non sa niente: quella scritta adesso parte lo stesso", scritto().slice(-120));
while (schedeT().length > 1) schedeT().at(-1).querySelector("i").click();
const tre = await mentre("installa", "dir");
stop.click();
await libero();
await pausa(1500);
ver(comandi().length === tre + 1, "fermandolo non parte niente", comandi().slice(tre));
const quattro = await mentre("installa", "dir");
Object.defineProperty(document, "hidden", { value: true, configurable: true });
ver(await finche(() => comandi().length === quattro + 2, 15000), "va avanti anche con la finestra dietro le altre", comandi().slice(quattro));
delete document.hidden;
await libero();
await mentre("npm run dev", "x");
await apri("attivita");
const nLette = chieste("leggi").length;
await pausa(12000);
ver(chieste("leggi").length - nLette <= 4, "ma senza chiedere a raffica le scritte di un programma che non si guarda", chieste("leggi").length - nLette);
await apri("terminale");
stop.click();
await libero();
scrivi("cd ..");
await finche(() => segno.textContent === "prova ›");

// ---- piu' righe incollate
const incolla = (testo, prima = "") => {
  const dati = new DataTransfer();
  dati.setData("text/plain", testo);
  const e = new ClipboardEvent("paste", { clipboardData: dati, bubbles: true, cancelable: true });
  campoT.focus();
  campoT.value = prima;
  campoT.dispatchEvent(e);
  const esce = e.defaultPrevented ? campoT.value : "come prima";
  campoT.value = "";
  return esce;
};
const partiti = comandi().length;
for (const [testo, vuole, nome] of [
  ["npm install\nnpm run dev\n", "npm install && npm run dev", "due righe incollate restano due comandi"],
  ["$ npm install   # le librerie\r\n\r\n# poi l'app\r\n$ npm run dev # avvia l'app\r\n", "npm install && npm run dev", "senza i «$» e i commenti delle guide"],
  ["PS C:\\sito> npm install\nPS C:\\sito> npm run dev", "npm install && npm run dev", "copiate da un altro terminale"],
  ["docker run \\\n  -p 80:80 \\\n  sito\ndocker ps", "docker run -p 80:80 sito && docker ps", "una riga che va a capo con «\\» e' una sola"],
  ["npm install &&\nnpm run dev", "npm install && npm run dev", "«&&» in fondo alla riga non si raddoppia"],
  ['git commit -m "uno # 1\ndue"\ngit push', 'git commit -m "uno # 1 due" && git push', "un testo fra virgolette resta intero"],
  ['$env:PORT = "4000"\nGet-ChildItem', '$env:PORT = "4000"; Get-ChildItem', "PowerShell vuole il punto e virgola"],
  // un comando solo su piu' righe
  ["curl -X POST https://esempio.it/api \\\n  -H 'Content-Type: application/json' \\\n  -d '{\n    \"name\": \"Lia\",\n    \"eta\": 3\n  }'\nls", "curl -X POST https://esempio.it/api -H 'Content-Type: application/json' -d '{ \"name\": \"Lia\", \"eta\": 3 }' && ls", "un JSON fra apici su piu' righe resta intero"],
  ["Invoke-RestMethod https://esempio.it/api -Method Post -Body '{\n  \"name\": \"Lia\"\n}'", "Invoke-RestMethod https://esempio.it/api -Method Post -Body '{ \"name\": \"Lia\" }'", "anche in PowerShell"],
  ["$corpo = @{\n  name = \"Lia\"\n}\nInvoke-RestMethod https://esempio.it/api -Body $corpo", "$corpo = @{ name = \"Lia\" }; Invoke-RestMethod https://esempio.it/api -Body $corpo", "una tabella di PowerShell"],
  ["$corpo = @{\n  # chi e'\n  name = \"Lia\" # il nome\n  eta  = 3\n}", "$corpo = @{ name = \"Lia\"; eta  = 3 }", "con piu' voci e le note in mezzo"],
  ["$voci = @(\n  'a',\n  'b'\n)\nGet-ChildItem |\nForEach-Object {\n  $_.Name\n  $_.Length\n}", "$voci = @( 'a', 'b' ); Get-ChildItem | ForEach-Object { $_.Name; $_.Length }", "un elenco e un blocco"],
  ["echo it's ok\necho l'altro\ndir", "echo it's ok && echo l'altro && dir", "l'apostrofo di una parola non apre niente"],
  ["C:\\Python\\python.exe prova.py > log.txt\ntype log.txt", "C:\\Python\\python.exe prova.py > log.txt && type log.txt", "un comando col percorso intero e «>» resta intero"],
  ["C:\\x\\avvia.exe 2>&1\nC:\\x\\avvia.exe a 2> errori.txt", "C:\\x\\avvia.exe 2>&1 && C:\\x\\avvia.exe a 2> errori.txt", "anche con «2>»"],
  ["(.venv) PS C:\\sito> pip install flask\n(.venv) $ flask run\nC:\\>dir > lista.txt\nC:\\Lia Verdi>cd sito", "pip install flask && flask run && dir > lista.txt && cd sito", "l'inizio del terminale si toglie anche con l'ambiente davanti"],
  ["npm install", "come prima", "una riga sola la incolla il browser"],
]) { const esce = incolla(testo); ver(esce === vuole, nome, esce); }
ver(incolla("a\nb", "cd sotto && ") === "cd sotto && a && b", "si aggiungono a quello che c'e' gia'");
ver(incolla("curl -d '{\n" + "\"a\": 1,\n".repeat(20000)) === "come prima", "un file intero incollato per sbaglio non ferma la pagina");
ver(comandi().length === partiti, "e senza Invio non parte niente");
scrivi("npm run dev");
await pausa(3000);
ver(incolla("uno\ndue") === "come prima", "a un programma che aspetta il testo arriva com'e'");
stop.click();
await libero();

// ---- le Attivita' dicono il vero
const conta = () => pan.querySelector('[data-vista="attivita"] .pp-conta')?.textContent || "", vistaA = pan.querySelector(".pa");
const elenchi = async (ms) => { const prima = chieste("elenco").length; await pausa(ms); return chieste("elenco").length - prima; };
let nascosta = false;
Object.defineProperty(document, "hidden", { configurable: true, get: () => nascosta });
const nascondi = (si) => { nascosta = si; document.dispatchEvent(new Event("visibilitychange")); };
await entra("s1", "T9");
await apri("attivita");
await pausa(500);
const vuotoA = vistaA.firstElementChild;
const adagio = await elenchi(41000);
ver(/Niente in background/.test(vistaA.textContent) && adagio >= 1 && adagio <= 2 && vistaA.firstElementChild === vuotoA, "senza niente di acceso si ricontrolla di rado, e la vista non lampeggia", adagio);
await apri("terminale");
ver(await elenchi(30000) === 0, "e se non si guardano per niente");
scrivi("zitto");
await pausa(9000);
ver(conta() === "1", "un programma acceso dal Terminale si conta subito, senza passare dalle Attivita'", conta());
stop.click();
await libero();
ver(await finche(() => conta() === "", 3000), "e quando finisce non si conta piu'", conta());
scrivi("npm run dev");
const sito = () => [...pan.querySelectorAll(".pb-casa:not([hidden]) .pb-voce")].map((x) => x.textContent).join("|"); // nella scheda vuota, se si vede
ver(await finche(() => sito() === "localhost:3000", 5000), "un sito acceso dal Terminale si trova nella scheda vuota del Browser", sito());
stop.click();
await libero();
await finche(() => sito() === "", 3000);
scrivi("npm run dev");
ver(await finche(() => sito() === "localhost:3000", 5000), "anche il secondo della stessa scheda", sito());
const acceso = PC.n;
await apri("attivita");
await pausa(300);
ver(await elenchi(9000) === 3 && voceA(acceso).classList.contains("accesa"), "con qualcosa di acceso le Attivita' si aggiornano ogni 3 secondi");
nascondi(true);
await pausa(3500);
const daNascosta = await elenchi(30000);
PC.prog[acceso].finisce(0);
nascondi(false);
ver(await finche(() => voceA(acceso)?.classList.contains("finita"), 1000) && daNascosta === 0, "Jack ridotto a icona non chiede niente, e quando torna l'elenco e' quello di adesso", [daNascosta, voceA(acceso)?.className]);

// Il PC non c'e': si dice, invece di «Niente in background» o di un «In corso» di prima
await apri("terminale");
scrivi("zitto");
await pausa(9000);
await apri("attivita");
await pausa(300);
PC.giu = "PC non è collegato: deve essere acceso con Jack aperto.";
await pausa(3500);
ver(vistaA.textContent === PC.giu && conta() === "1", "senza il PC le Attivita' dicono che non e' collegato", [vistaA.textContent, conta()]);
PC.giu = "";
ver(await finche(() => voceA(PC.n)?.classList.contains("accesa"), 4000), "e quando torna si rivedono da sole");
const lentoA = S.su["/api/code/editor"], detto = () => (uno("#avviso")?.hidden ? "" : uno("#avviso")?.textContent || "");
S.su["/api/code/editor"] = async (init) => { if (JSON.parse(init.body).azione !== "attivita_ferma") return lentoA(init); await pausa(5000); return J({ error: "PC è spento (o Jack non è aperto)." }, 400); };
tasto(PC.n, "Ferma").click();
await pausa(200);
ver(/^Si sta fermando/.test(voceA(PC.n).querySelector(".pa-sotto").textContent) && !tasto(PC.n, "Ferma"), "«Ferma» si vede subito", voceA(PC.n).textContent);
ver(!detto() && await finche(() => detto() === "PC è spento (o Jack non è aperto).", 7000) && !!tasto(PC.n, "Ferma"), "e se non riesce si sa perche', e si puo' riprovare", detto());
S.su["/api/code/editor"] = lentoA;
await pausa(1000);
tasto(PC.n, "Ferma").click();
ver(await finche(() => voceA(PC.n).classList.contains("fermata") && conta() === "", 2000), "fermato", voceA(PC.n).className);

// Un programma di Jack finisce, o lo ferma lui, mentre guardi altro
await apri("terminale");
for (const [come, fai] of [["finisce da solo", (n) => { PC.prog[n].finisce(0); S.arriva({ t: "risveglio", c: "T9" }); }], ["l'ha fermato Jack mentre rispondeva", (n) => { PC.prog[n].finisce(1); window.dispatchEvent(new Event("jack-invio-finito")); }]]) {
  const suo = avvia({ comando: "zitto", chat: "T9", di: "jack", progetto: "s1" }).n;
  window.dispatchEvent(new CustomEvent("jack-attivita", { detail: {} }));
  await finche(() => conta() === "1", 2000);
  const era = conta();
  fai(suo);
  ver(await finche(() => conta() === "", 2000) && era === "1", `un programma di Jack: ${come}, e il numero scende`, [era, conta()]);
}

// Due siti uguali da cartelle diverse: si sa quale si ferma
await entra("s1", "T14");
await apri("terminale");
scrivi("cd sotto && npm run dev");
await finche(() => !stop.hidden);
pan.querySelector(".pt-schede > .icona-azione").click();
scrivi("npm run dev");
await finche(() => !stop.hidden);
await apri("attivita");
await pausa(500);
const sottoNome = [...pan.querySelectorAll(".pa-voce")].filter((x) => x.querySelector(".pa-nome").textContent === "npm run dev").map((x) => x.querySelector(".pa-sotto").textContent.replace(/\d+ s/, "N s"));
ver(sottoNome.join("|") === "In corso · N s|In corso · N s · sotto", "due «npm run dev» accesi in cartelle diverse si distinguono", sottoNome);
Object.values(PC.prog).filter((p) => p.chat === "T14").forEach((p) => p.accesa && p.finisce(0));
await apri("terminale");

// ---- comandi che scrivono molto, e barre che avanzano
await entra("s1", "T11");
inputEl.focus();
scrivi("lungo");
await libero();
ver(righe().length === 4000 && difila(righe()) && righe()[0] === 1, "di un comando che scrive 4.000 righe si vedono tutte", [righe().length, righe()[0]]);
ver(chieste("leggi").filter((b) => b.chat === "T11").length === 2 && uscita.scrollTop + uscita.clientHeight > uscita.scrollHeight - 5, "in due letture, e si resta in fondo", chieste("leggi").filter((b) => b.chat === "T11").length);
scrivi("enorme");
await libero();
const lungoCosi = scritto(), pezziT = uscita.children.length;
ver(lungoCosi.length < 220000 && lungoCosi.length > 150000 && lungoCosi.endsWith("riga 40000\n") && difila(righe()), "di mezzo milione di lettere restano le ultime, senza buchi", [lungoCosi.length, lungoCosi.slice(-40)]);
ver(pezziT > 15 && [...uscita.children].every((x) => x.textContent.length < 25000), "a pezzi piccoli, che la pagina disegna in fretta", pezziT);
ver(document.activeElement === inputEl, "e chi scriveva a Jack non perde il cursore", document.activeElement?.className);
schedeT().at(-1).nextElementSibling.click();
schedeT()[0].click();
ver(scritto() === lungoCosi && uscita.children.length === pezziT && !uscita.querySelector(".nuova"), "cambiando scheda e tornando e' tutto li'");
scrivi("cls");
scrivi("barra");
await finche(() => /% ###/.test(scritto()), 3000);
await pausa(700);
ver((scritto().match(/%/g) || []).length === 1, "una barra che avanza resta una riga sola", scritto());
await libero();
ver(scritto().endsWith("scarico\n100%\nfatto\n"), "e alla fine si vede com'e' finita", scritto());
PC.vecchio = true;
scrivi("lungo");
await libero();
ver(scritto().includes("…") && righe().at(-1) === 4000 && stop.hidden, "con un Jack di prima sul PC: le ultime, come prima");
PC.vecchio = false;
const ampio = avvia({ comando: "zitto", chat: "T11", di: "jack", progetto: "s1" });
ampio.dice(Array.from({ length: 9000 }, (_, i) => `riga ${i + 1}\n`).join(""));
await apri("attivita");
await finche(() => voceA(ampio.n), 4000);
const lettiPrima = chieste("leggi").length;
tasto(ampio.n, "Vedi le scritte").click();
await pausa(1000);
ver(chieste("leggi").length - lettiPrima <= 2 && scritto().startsWith("…") && righe().at(-1) === 9000 && righe().length > 1500, "«Vedi le scritte» mostra subito le ultime, senza farle scorrere tutte", [chieste("leggi").length - lettiPrima, righe().length]);

// ---- «activate», «set PORT=4000»: valgono per i comandi dopo, in quella scheda
await entra("s1", "T5");
await apri("terminale");
scrivi("cd sotto && .venv\\Scripts\\activate");
ver(await finche(() => segno.textContent === "(.venv) sotto ›", 3000) && scritto() === "› cd sotto && .venv\\Scripts\\activate" && comandi().at(-1) === 'cd /d "C:\\prova\\sotto" && .venv\\Scripts\\activate', "l'ambiente attivato si vede davanti al comando, come in un terminale", [segno.textContent, scritto(), comandi().at(-1)]);
scrivi("set PORT=4000 && dove");
await finche(() => quante("porta") === 1);
await libero();
scrivi("dove");
ver(await finche(() => quante("python .venv, porta 4000\n") === 2) && comandi().at(-1) === 'cd /d "C:\\prova\\sotto" && dove', "e vale per i programmi dopo, anche insieme a «set»", [scritto(), comandi().slice(-3)]);
await libero();
ver(!Object.values(PC.prog).some((p) => p.chat === "T5" && !["dove", "set PORT=4000 && dove", 'cd /d "sotto" && cd'].includes(p.comando)), "fra le attivita' restano solo i programmi", Object.values(PC.prog).filter((p) => p.chat === "T5").map((p) => p.comando));
scrivi("manca\\Scripts\\activate");
ver(await finche(() => scritto().endsWith("percorso specificato.\n")) && segno.textContent === "(.venv) sotto ›", "un'attivazione sbagliata dice perche', e resta quella di prima", scritto());
pan.querySelector(".pt-schede > .icona-azione").click();
scrivi("dove");
ver(await finche(() => scritto().includes("python del PC, porta solita\n")) && segno.textContent === " ›", "un'altra scheda non la vede", scritto());
schedeT()[0].click();
scrivi("deactivate");
await finche(() => segno.textContent === "sotto ›");
scrivi("dove");
ver(await finche(() => scritto().endsWith("python del PC, porta 4000\n")), "«deactivate» la spegne", [segno.textContent, scritto()]);
await libero();
scrivi("source .venv/Scripts/activate");
await finche(() => segno.textContent.startsWith("(.venv)"));
scrivi("zitto");
await finche(() => !stop.hidden);
for (let i = 3; i < 13; i++) { await entra("s" + i, "X" + i); scrivi("echo passo"); await pausa(300); }
await entra("s1", "T5");
await finche(() => !stop.hidden);
stop.click();
await libero();
ver(segno.textContent === "(.venv) sotto ›", "ricaricando la pagina un programma acceso ritrova anche il suo ambiente", segno.textContent);
PC.ambienti = {}; // Jack sul PC e' ripartito
const primaPerso = PC.n;
["dove", "dove", "dove"].forEach(scrivi);
await pausa(1500);
ver(quante("attivalo di nuovo") === 1 && PC.n === primaPerso && segno.textContent === "sotto ›", "se Jack sul PC e' ripartito lo dice, e non parte niente col Python sbagliato", [scritto(), PC.n - primaPerso]);
scrivi("dove");
ver(await finche(() => scritto().endsWith("python del PC, porta solita\n")), "poi si va avanti", scritto());
await libero();
const riconosce = async (riga) => { scrivi(riga); await finche(() => comandi().at(-1)?.endsWith(riga), 3000); const b = chieste("avvia").at(-1); await libero(); return b.comando.endsWith(riga) && b.prepara; };
const siPrepara = ["activate", ".\\.venv\\Scripts\\Activate.ps1", '& ".\\il mio\\Scripts\\Activate.ps1"', "call venv\\Scripts\\activate.bat", '"C:\\il mio\\Scripts\\activate"', "activate dati", "conda activate dati", 'set "A=1&2"', "set PATH=C:\\x;%PATH%", '$env:A = "1"', "export A='x;y' B=2", "unset A", ". ./variabili.sh"];
const noPrepara = ["set", "set PORT", "set /p NOME=Come ti chiami?", "npm run activate", "python scripts/activate.py", "export A=1; npm run altro", "set A=1 & echo x", "setx A 1", "echo set A=1", '$env:A="1"; flask run', ". ./variabili.sh && avvio", "./activate-tutto.sh"];
const sbagliate = [];
for (const r of siPrepara) if (await riconosce(r) !== true) sbagliate.push(r);
for (const r of noPrepara) if (await riconosce(r) !== false) sbagliate.push(r);
ver(!sbagliate.length, "si riconosce chi prepara le variabili, e non chi gli assomiglia", sbagliate);
await entra("s1", "T5n");
["manca\\Scripts\\activate", "dove"].forEach(scrivi);
ver(await finche(() => scritto().endsWith("python del PC, porta solita\n")) && !uscita.querySelector(".info") && !scritto().includes("attivalo di nuovo"), "in una scheda nuova un'attivazione che non riesce non ferma i comandi dopo", scritto());
await libero();
scrivi("source installa.sh");
ver(await finche(() => scritto().endsWith("passo 1\n")) && !stop.hidden && segno.textContent === "›", "«source installa.sh» si legge mentre lavora, e si puo' fermare", scritto());
await pausa(25000);
ver(!stop.hidden && await finche(() => stop.hidden, 8000) && scritto().endsWith("passo 2\n") && segno.textContent === "(dati) sotto ›", "dura quanto serve, e alla fine la scheda resta come l'ha lasciata", [scritto(), segno.textContent]);
scrivi("dove");
ver(await finche(() => scritto().endsWith("python dati, porta solita\n")) && comandi().at(-1) === 'cd /d "C:\\prova\\sotto" && dove', "anche per i comandi dopo", comandi().at(-1));
await libero();
PC.vecchio = true;
await entra("s2", "T5v");
scrivi("set PORT=5000 && dove");
ver(await finche(() => scritto().includes("porta 5000\n")) && comandi().at(-1) === "set PORT=5000 && dove" && !uscita.querySelector(".info"), "con un Jack di prima sul PC la riga parte tutta insieme, come prima", [scritto(), comandi().slice(-2)]);
await libero();
scrivi("set PORT=5000");
ver(await finche(() => quante("vale solo per questa riga") === 1), "e da sola si sa subito che vale solo li'", scritto());
await libero();
PC.vecchio = false;

// Nel programma per Windows: si accende un sito e si passa subito al Browser, prima che dica dove sta
window.pywebview = { api: { browser: async () => ({ ok: true, davanti: 0 }) } };
window.dispatchEvent(new Event("pywebviewready"));
await pausa(300);
FA["npm start"] = (p) => { setTimeout(() => { p.indirizzo = "http://localhost:5173/"; }, 6000); };
await entra("s1", "exe");
await apri("terminale");
scrivi("npm start");
await pausa(300);
await apri("anteprima");
ver(await finche(() => sito() === "localhost:5173", 12000), "il sito compare nella scheda vuota appena e' pronto", sito());
await pausa(3500);
const daPronto = await elenchi(18000);
ver(daPronto <= 1, "e poi si ricontrolla di rado", daPronto);
const rifatti = [];
new MutationObserver((m) => rifatti.push(...m)).observe(pan.querySelector(".pb-voci"), { childList: true });
const giriB = await elenchi(65000);
ver(giriB >= 3 && !rifatti.length, "finche' non cambia niente i pulsanti restano quelli: il clic non si perde", [giriB, rifatti.length]);
PC.prog[PC.n].finisce(0);
ver(await finche(() => sito() === "", 25000), "ma il sito che si spegne se ne va", sito());
'''

righe = pagina_vera.prova(SCENARI, secondi=15000, miei=("pannello-browser.js", "jackcode.js", "chat-invio.js"), code=True)
if righe is None:
    print("SALTATA  nessun browser utilizzabile")
    sys.exit(0)
print("\n".join(righe))
ok = not any(r.startswith("FAIL") for r in righe) and any(r.endswith("arrivato in fondo") for r in righe)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
