"""La prova del telefono col tocco di prima (si aspetta la risposta fra dito giu' e dito su), scrivendo che cosa ha visto la pagina."""
import pathlib, sys
R = pathlib.Path.cwd(); f = R / "tests" / "test_guida_pulsanti.py"; t = f.read_text(encoding="utf-8")
i = t.index("            # tutti e due insieme"); j = t.index("            return\n", i)
t = t[:i] + '''            await self.s.valuta("""(() => { window.__ev = []; if (window.__sente) return; window.__sente = 1;
              for (const k of ["touchstart", "touchend", "touchcancel", "pointerdown", "pointerup", "pointercancel", "contextmenu", "mousedown", "click"]) addEventListener(k, (e) => window.__ev.push(k + "@" + Math.round(performance.now()) + ":" + (e.target.id || e.target.className || e.target.tagName)), true); })()""")
            t0 = time.monotonic()
            await self.s.manda("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}]); t1 = time.monotonic()
            await self.s.manda("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[]); t2 = time.monotonic()
            await asyncio.sleep(.4)
            print(f"   TOCCO giu' {1000 * (t1 - t0):.0f} ms, su {1000 * (t2 - t1):.0f} ms", await self.s.valuta("window.__ev.join(' ')"), flush=True)
''' + t[j:]
sys.path[:0] = [str(R / "tests"), str(R)]; sys.argv = [str(f), "telefono"]
exec(compile(t, str(f), "exec"), {"__name__": "__main__", "__file__": str(f)})
