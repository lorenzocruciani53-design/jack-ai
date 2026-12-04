const messaggiEl = document.getElementById("messaggi");
const formEl = document.getElementById("form-invio");
const inputEl = document.getElementById("input-messaggio");
const modelloEl = document.getElementById("modello");
const ricercaWebEl = document.getElementById("ricerca-web");
const leggiVoceEl = document.getElementById("leggi-voce");
const btnMic = document.getElementById("btn-mic");

function aggiungiMessaggio(ruolo, testo) {
  const div = document.createElement("div");
  div.className = "msg " + (ruolo === "user" ? "utente" : ruolo === "assistant" ? "jack" : "errore");
  div.textContent = testo;
  messaggiEl.appendChild(div);
  messaggiEl.scrollTop = messaggiEl.scrollHeight;
  return div;
}

async function caricaModelli() {
  const r = await fetch("/api/models");
  const dati = await r.json();
  for (const m of dati.models) {
    const opt = document.createElement("option");
    opt.value = m.id;
    opt.textContent = m.label;
    modelloEl.appendChild(opt);
  }
}

async function caricaStoria() {
  const r = await fetch("/api/history");
  if (!r.ok) return;
  const dati = await r.json();
  for (const m of dati.messages) {
    if (m.role === "user" || m.role === "assistant") {
      aggiungiMessaggio(m.role, m.content);
    }
  }
}

function leggiAVoce(testo) {
  if (!leggiVoceEl.checked || !("speechSynthesis" in window)) return;
  const u = new SpeechSynthesisUtterance(testo);
  u.lang = "it-IT";
  window.speechSynthesis.speak(u);
}

async function inviaMessaggio(testo) {
  aggiungiMessaggio("user", testo);
  const corpo = {
    message: testo,
    model: modelloEl.value || null,
    web_search: ricercaWebEl.checked,
  };
  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    });
    const dati = await r.json();
    if (!r.ok) {
      aggiungiMessaggio("errore", dati.error || "Errore sconosciuto");
      return;
    }
    aggiungiMessaggio("assistant", dati.reply);
    leggiAVoce(dati.reply);
  } catch (e) {
    aggiungiMessaggio("errore", "Errore di rete: " + e.message);
  }
}

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  const testo = inputEl.value.trim();
  if (!testo) return;
  inputEl.value = "";
  inviaMessaggio(testo);
});

inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    formEl.requestSubmit();
  }
});

// Riconoscimento vocale (microfono) - Web Speech API, gratis, lato browser.
const SpeechRecognitionImpl = window.SpeechRecognition || window.webkitSpeechRecognition;
let riconoscimento = null;
let ascoltoAttivo = false;

if (SpeechRecognitionImpl) {
  riconoscimento = new SpeechRecognitionImpl();
  riconoscimento.lang = "it-IT";
  riconoscimento.interimResults = false;

  riconoscimento.onresult = (event) => {
    const testo = event.results[0][0].transcript;
    inputEl.value = testo;
  };
  riconoscimento.onend = () => {
    ascoltoAttivo = false;
    btnMic.classList.remove("attivo");
  };
  riconoscimento.onerror = () => {
    ascoltoAttivo = false;
    btnMic.classList.remove("attivo");
  };

  btnMic.addEventListener("click", () => {
    if (ascoltoAttivo) {
      riconoscimento.stop();
      return;
    }
    ascoltoAttivo = true;
    btnMic.classList.add("attivo");
    riconoscimento.start();
  });
} else {
  btnMic.disabled = true;
  btnMic.title = "Riconoscimento vocale non supportato da questo browser (prova Chrome/Edge)";
}

caricaModelli();
caricaStoria();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/static/sw.js").catch(() => {});
}
