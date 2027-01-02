"""La prova del telefono, guardando a ogni fotogramma se la pagina diventa piu' larga dello schermo, e che cosa sporge."""
import pathlib, sys
R = pathlib.Path.cwd(); f = R / "tests" / "test_guida_pulsanti.py"; t = f.read_text(encoding="utf-8")
def cambia(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:60]); t = t.replace(a, b)
cambia(t[t.index('  window.__detti = []; window.__misure'):t.index('})()"""', t.index('  window.__detti = []; window.__misure')) + 7], '''  window.__detti = []; window.__misure = []; window.__larga = [];
  let prima = "";
  const giro = () => { requestAnimationFrame(giro); const ora = innerWidth + "x" + innerHeight + " doc " + (document.scrollingElement?.scrollWidth || 0);
    if (ora === prima) return; prima = ora;
    const chi = []; if (innerWidth > 391 || (document.scrollingElement?.scrollWidth || 0) > 391) for (const e of document.querySelectorAll("body *")) { const r = e.getBoundingClientRect(); if (r.width && r.right > 391) { chi.push((e.id ? "#" + e.id : e.tagName + "." + String(e.className?.baseVal ?? e.className).slice(0, 40)) + " " + Math.round(r.left) + ">" + Math.round(r.right) + " " + getComputedStyle(e).position); if (chi.length > 9) break; } }
    if (innerWidth > 391) if (window.__radice) for (const e of window.__radice.querySelectorAll("*")) { const q = e.getBoundingClientRect(); if (q.width && q.right > 391) chi.push("GUIDA " + e.tagName + "." + String(e.className?.baseVal ?? e.className) + " " + Math.round(q.left) + ">" + Math.round(q.right) + " " + getComputedStyle(e).position + " " + e.getAnimations().map((a) => a.animationName || a.id || "moto").join("+")); }
    window.__larga.push(Math.round(performance.now()) + " " + ora + " scala " + visualViewport.scale.toFixed(3) + (chi.length ? " | " + chi.join(" ; ") : "")); };
  requestAnimationFrame(giro);
})()"""''')
cambia('        ver(not guasto, f"{\'telefono\' if dito else \'computer\'}: {p.nome} · "', '''        for riga in await s.valuta("window.__larga.splice(0)"): print("   LARGA", p.nome, "|", riga, flush=True)
        ver(not guasto, f"{'telefono' if dito else 'computer'}: {p.nome} · "''')
sys.path[:0] = [str(R / "tests"), str(R)]
import os
for k in ("SUPABASE_URL", "SUPABASE_KEY"): os.environ[k] = ""
from app import pc_guida
nomi = [n for n in dir(pc_guida) if isinstance(getattr(pc_guida, n), str) and 'attachShadow({ mode: "closed" })' in getattr(pc_guida, n)]; print("dove:", nomi)
for n in nomi: setattr(pc_guida, n, getattr(pc_guida, n).replace('radice = ospite.attachShadow({ mode: "closed" })', 'radice = window.__radice = ospite.attachShadow({ mode: "closed" })'))
sys.argv = [str(f), "telefono"]
exec(compile(t, str(f), "exec"), {"__name__": "__main__", "__file__": str(f)})
