// «Avvisami quando apre» (app/sito_chiuso.py): finche' Jack non e' aperto, chi arriva dai video lascia l'email e riceve un messaggio solo, quel giorno.
(() => {
  const f = document.getElementById("avvisami-modulo");
  if (!f) return;
  const nota = f.querySelector("[role=status]"), manda = f.querySelector("button");
  f.onsubmit = async (e) => {
    e.preventDefault();
    if (manda.disabled) return;
    manda.disabled = true; nota.textContent = "";
    let r, dati = {};
    try {
      r = await fetch("/api/avvisami/sito", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: f.email.value, testo: f.testo.value, sito: f.sito.value }) });
      dati = await r.json();
    } catch { /* senza rete: lo dice la frase qui sotto */ }
    manda.disabled = false;
    if (!r?.ok) { nota.textContent = dati.error || "Il messaggio non è partito: riprova tra un minuto."; return; }   // quello che ha scritto resta li'
    const fatto = document.createElement("p");
    fatto.className = "non-ancora-sotto"; fatto.setAttribute("role", "status"); fatto.textContent = "Fatto. Ti scriviamo una volta sola, quando Jack apre.";
    f.replaceWith(fatto);
  };
})();
