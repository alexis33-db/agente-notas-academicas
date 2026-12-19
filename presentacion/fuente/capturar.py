"""Captura cada diapositiva del HTML a PNG (1920x1080) con Edge, para revisarlas.

Uso: python -X utf8 capturar.py <carpeta_salida> <deck.html>
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    nav = p.chromium.launch(channel="msedge")
    pag = nav.new_page(viewport={"width": 1920, "height": 1080})
    ruta = Path(sys.argv[2]).resolve()
    pag.goto(ruta.as_uri())
    pag.emulate_media(media="print")
    pag.evaluate("document.fonts.ready.then(() => true)")
    pag.wait_for_timeout(700)  # deja terminar la transición de la primera hoja
    # Avisa si algo se sale de su diapositiva o si un texto queda cortado en su caja.
    desbordes = pag.evaluate("""() => {
      const out = [];
      document.querySelectorAll('.slide').forEach(s => {
        const sr = s.getBoundingClientRect();
        const pie = s.querySelector('.pie').getBoundingClientRect();
        s.querySelectorAll('*').forEach(el => {
          if (el.closest('.pie') || el.closest('.membrete') || el.closest('svg')) return;
          const r = el.getBoundingClientRect();
          if (r.width === 0 || r.height === 0) return;
          if (r.bottom > pie.top - 8 && !el.closest('.libreta')) out.push(`hoja ${s.dataset.n}: ${el.tagName}.${el.className} toca el pie (${Math.round(r.bottom)} > ${Math.round(pie.top)})`);
          if (r.right > sr.right - 100) out.push(`hoja ${s.dataset.n}: ${el.tagName}.${el.className} se sale por la derecha (${Math.round(r.right - sr.left)})`);
        });
        s.querySelectorAll('.caja').forEach(c => { if (c.scrollHeight > c.clientHeight + 1) out.push(`hoja ${s.dataset.n}: caja cortada: ${c.textContent.slice(0, 40)}`); });
      });
      return [...new Set(out)].slice(0, 40);
    }""")
    for d in desbordes:
        print("AVISO", d)
    for el in pag.query_selector_all(".slide"):
        n = int(el.get_attribute("data-n"))
        el.screenshot(path=str(salida / f"hoja_{n:02d}.png"))
    print("capturas:", len(pag.query_selector_all(".slide")))
    nav.close()
