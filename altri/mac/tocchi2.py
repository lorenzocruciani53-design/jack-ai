"""La prova del telefono com'e', con una differenza sola. python tocchi2.py attesa|racconta"""
import pathlib, sys
modo = sys.argv[1]
R = pathlib.Path.cwd(); f = R / "tests" / "test_guida_pulsanti.py"; t = f.read_text(encoding="utf-8")
def cambia(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:60]); t = t.replace(a, b)
if modo == "attesa":
    cambia('                await self.foto(f"{foto}-{giro + 1}")\n', '                await self.foto(f"{foto}-{giro + 1}")\n                await asyncio.sleep(.3)\n')
if modo == "racconta":
    cambia('  window.__detti = [];\n})()"""', '''  window.__detti = []; window.__ev = [];
  for (const k of ["pointerdown", "pointerup", "pointercancel", "contextmenu", "mousedown", "click", "resize"]) addEventListener(k, (e) => window.__ev.push(k + "@" + Math.round(performance.now()) + ":" + (e.target.id || String(e.target.className).slice(0, 20) || e.target.tagName) + ":" + Math.round(e.clientY || 0) + ":" + innerHeight), true);
})()"""''')
    cambia('                return visti, f"dopo {len(visti)} passi non indica niente"', '''                print("   PERSO", await self.s.valuta("JSON.stringify([window.__ev.slice(-14), !!document.querySelector('#menu-contestuale'), innerHeight, visualViewport.height, screen.height, outerHeight, performance.now() | 0])"), flush=True)
                return visti, f"dopo {len(visti)} passi non indica niente"''')
    cambia('            await self.clic(d["x"], d["y"])\n        return visti, "non finisce mai"', '''            print("   TOCCO", d["scritta"][:14], round(d["y"]), await self.s.valuta("performance.now() | 0"), flush=True)
            await self.clic(d["x"], d["y"])
        return visti, "non finisce mai"''')
sys.path[:0] = [str(R / "tests"), str(R)]; sys.argv = [str(f), "telefono"]
exec(compile(t, str(f), "exec"), {"__name__": "__main__", "__file__": str(f)})
