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
const PC = window.PC = { n: 0, prog: {}, chieste: [], giu: "", stato: 400, cartelle: new Set(["C:\\", "C:\\prova", "C:\\prova\\sotto", "C:\\prova\\sotto\\più giù", "C:\\altra", "D:\\"]) };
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
  "sbaglia": (p) => { p.dice("male\n"); p.finisce(3); },
  "lento": (p) => { setTimeout(() => { p.dice("fatto\n"); p.finisce(0); }, 5000); },
};
function avvia(b) {
  const p = { n: ++PC.n, comando: b.comando, chat: b.chat, di: b.di || "utente", accesa: true, codice: null, fermata: false, nato: Date.now(), testo: "", indirizzo: "", dove: DI[b.progetto] };
  p.dice = (t) => { p.testo += t; };
  p.finisce = (codice) => { clearInterval(p.giro); p.accesa = false; p.codice = codice; };
  let resto = b.comando, m;
  while ((m = resto.match(/^cd \/d "([^"]+)"(?: && |$)/))) {
    const x = vai(p.dove, m[1]);
    if (!PC.cartelle.has(x)) { p.dice("Impossibile trovare il percorso specificato.\n"); p.finisce(1); break; }
    p.dove = x;
    resto = resto.slice(m[0].length);
  }
  PC.prog[p.n] = p;
  if (!p.accesa) return p;
  if (FA[resto]) FA[resto](p);
  else setTimeout(() => { p.dice(resto === "cd" ? p.dove + "\n" : resto === "dir" ? `qui ${p.dove}\n` : /^echo /.test(resto) ? resto.slice(5) + "\n" : `non conosco ${resto}\n`); p.finisce(/^(cd|dir|echo .*)$/.test(resto) ? 0 : 1); }, 80);
  return p;
}
const scheda = (p) => ({ n: p.n, comando: p.comando, di: p.di, accesa: p.accesa, codice: p.codice, fermata: p.fermata, secondi: Math.round((Date.now() - p.nato) / 1000), ultima: "", indirizzo: p.indirizzo });
S.su["/api/code/editor"] = async (init) => {
  const b = JSON.parse(init.body);
  if (!b.azione.startsWith("attivita_")) return J({ ok: true, voci: [], file: [], testo: "" });
  PC.chieste.push(b);
  await pausa(20);
  if (PC.giu) return J({ error: PC.giu }, PC.stato);
  if (b.azione === "attivita_elenco") return J({ ok: true, attivita: Object.values(PC.prog).filter((p) => p.chat === b.chat).map(scheda) });
  if (b.azione === "attivita_avvia") { const p = avvia(b); return J({ ok: true, ...scheda(p), testo: p.testo, da: 0, a: p.testo.length }); }
  const p = PC.prog[b.numero];
  if (!p || p.chat !== b.chat) return J({ error: "Quell'attività non c'è più." }, 400);
  if (b.azione === "attivita_ferma") { if (p.accesa) { p.fermata = true; p.finisce(1); } return J({ ok: true, ...scheda(p) }); }
  if (b.azione === "attivita_scrivi") { if (!p.accesa) return J({ error: "Quel programma è già finito." }, 400); p.legge?.(b.testo); return J({ ok: true }); }
  for (const fine = Date.now() + b.attesa * 1000; p.testo.length <= b.da && p.accesa && Date.now() < fine && !PC.giu;) await pausa(50);
  if (PC.giu) return J({ error: PC.giu }, PC.stato);
  return J({ ok: true, ...scheda(p), testo: p.testo.slice(b.da), da: b.da, a: p.testo.length });
};
const chieste = (azione) => PC.chieste.filter((b) => b.azione === "attivita_" + azione);

// ---- la pagina
await finche(() => document.body.classList.contains("code-home") && S.mandate !== null, 5000);
await pausa(1500);
uno("#novita")?.remove();
document.documentElement.dataset.animazioni = "off";
const pan = uno("#pannello-pc"), campoT = pan.querySelector(".pt-riga input"), uscita = pan.querySelector(".pt-uscita"), stop = pan.querySelector(".pt-stop"), segno = pan.querySelector(".pt-riga span");
const entra = async (id, chat) => { conversazioneAttivaId = chat; window.dispatchEvent(new CustomEvent("jack-progetto", { detail: { id, nome: id, luogo: { pc: "p1", pc_nome: "PC", cartella: DI[id], tipo: "cartella" } } })); await pausa(150); };
const apri = async (v) => { pan.dispatchEvent(new CustomEvent("mostra-vista", { detail: v })); await pausa(150); };
const scrivi = (t) => { campoT.value = t; pan.querySelector(".pt-riga").requestSubmit(); };
const scritto = () => uscita.textContent, quante = (s, che = scritto()) => che.split(s).length - 1;
const libero = async () => { await pausa(100); return finche(() => stop.hidden, 15000); };
const righe = () => [...scritto().matchAll(/riga (\d+)\n/g)].map((m) => Number(m[1]));
const difila = (v) => v.length > 0 && v.every((n, i) => n === v[0] + i);
const schedeT = () => [...pan.querySelectorAll(".pt-scheda")];
const voceA = (n) => [...pan.querySelectorAll(".pa-voce")].find((x) => x.querySelector(".pa-nome").textContent === PC.prog[n].comando);
const tasto = (n, tip) => [...(voceA(n)?.querySelectorAll(".pa-azioni button") || [])].find((x) => x.dataset.tip === tip);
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
PC.prog[1].comando = "altro"; // Jack sul PC e' ripartito: i numeri ricominciano e l'1 adesso e' un altro programma
PC.prog[1].testo += "roba d'altri\n";
ver(await finche(() => stop.hidden) && !scritto().includes("roba d'altri"), "un altro programma con lo stesso numero non si attacca alla scheda", scritto().slice(-200));
PC.prog[1].finisce(0);
scrivi("zitto");
await finche(() => !stop.hidden);
delete PC.prog[2];
ver(await finche(() => stop.hidden, 20000) && scritto().includes("non c'è più"), "un programma che non c'e' piu': finito", scritto().slice(-200));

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
'''

righe = pagina_vera.prova(SCENARI, secondi=600, miei=("pannello-browser.js", "jackcode.js", "chat-invio.js"), code=True)
if righe is None:
    print("SALTATA  nessun browser utilizzabile")
    sys.exit(0)
print("\n".join(righe))
ok = not any(r.startswith("FAIL") for r in righe) and any(r.endswith("arrivato in fondo") for r in righe)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
