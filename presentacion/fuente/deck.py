"""Presentación para la defensa del agente de notas — dirección «Acta de calificaciones».

Uso: python -X utf8 deck.py [salida.html]
Toma los datos reales del proyecto (prompts, casos, resultados y métricas) y genera un HTML
autocontenido (fuentes embebidas) para exponer en el navegador.
Navegación: flechas, espacio, Re Pág/Av Pág, Inicio/Fin, clic; F = pantalla completa.
"""
import base64
import html
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PROYECTO = AQUI.parents[1]
sys.path.insert(0, str(PROYECTO))

import casos_prueba as cp  # noqa: E402
from evaluar import leer_resultados, metricas  # noqa: E402
from prompts import PROMPT_BASE, PROMPT_MEJORADO  # noqa: E402

TOTAL = 0      # se calcula en construir()
ACTUAL = 0
FUENTES = {
    "Source Serif 4": ("source-serif-4", ((600, "normal"), (700, "normal"))),
    "IBM Plex Sans": ("ibm-plex-sans", ((400, "normal"), (500, "normal"), (600, "normal"), (700, "normal"), (400, "italic"))),
    "IBM Plex Mono": ("ibm-plex-mono", ((400, "normal"), (500, "normal"), (600, "normal"))),
    "Caveat": ("caveat", ((600, "normal"), (700, "normal"))),
}

BASE, MEJ = leer_resultados("base"), leer_resultados("mejorado")
MB, MM = metricas(BASE), metricas(MEJ)
R = {"base": {r["id"]: r for r in BASE}, "mejorado": {r["id"]: r for r in MEJ}}
FALLAS = {v: {i for i, r in R[v].items() if r["veredicto"] != "Correcto"} for v in R}
# Las notas a mano de los casos fallidos se escribieron para estos resultados; si cambian, hay que revisarlas.
NOTAS_FALLA = {("base", "C1"): "no registró", ("base", "O2"): "escribió el ensayo"}
assert {(v, i) for v in FALLAS for i in FALLAS[v]} == set(NOTAS_FALLA), FALLAS


def esc(texto):
    return html.escape(str(texto), quote=False)


def css_fuentes():
    reglas = []
    for familia, (carpeta, variantes) in FUENTES.items():
        for peso, estilo in variantes:
            datos = base64.b64encode((AQUI / "fuentes" / f"{carpeta}-latin-{peso}-{estilo}.woff2").read_bytes()).decode()
            reglas.append(f"@font-face{{font-family:'{familia}';font-style:{estilo};font-weight:{peso};"
                          f"font-display:block;src:url(data:font/woff2;base64,{datos}) format('woff2')}}")
    return "\n".join(reglas)


CSS = """
:root{--exterior:#E6E2D7;--papel:#FBFAF5;--blanco:#FFFFFF;--tinta:#17233B;--tenue:#5B6476;--azul:#2350C8;
  --azul-claro:#E6EDFB;--rojo:#C2362B;--rojo-claro:#FBEAE7;--verde:#1D7A48;--verde-claro:#E4F2E9;--regla:#D7DBE3;
  --margen:#E3A69D;
  --f-titulo:'Source Serif 4',Georgia,serif;--f-texto:'IBM Plex Sans','Segoe UI',sans-serif;
  --f-mono:'IBM Plex Mono',Consolas,monospace;--f-mano:'Caveat','Segoe Print',cursive}
*,*::before,*::after{box-sizing:border-box}
html,body{margin:0;height:100%}
body{background:var(--exterior);overflow:hidden;-webkit-font-smoothing:antialiased}
.deck{position:fixed;inset:0}
.slide{position:absolute;left:50%;top:50%;width:1920px;height:1080px;margin:-540px 0 0 -960px;
  transform:scale(var(--escala,1));overflow:hidden;background:var(--papel);color:var(--tinta);
  font-family:var(--f-texto);font-size:25px;line-height:1.4;padding:146px 130px 0 176px;
  visibility:hidden;opacity:0;transition:opacity .3s ease,visibility 0s linear .3s}
.slide.activa{visibility:visible;opacity:1;transition:opacity .3s ease}
.slide::before{content:"";position:absolute;left:120px;top:0;bottom:0;width:2px;background:var(--margen)}
p,h1,h2,h3,ul,ol,dl,dd,dt,figure,blockquote{margin:0}
ul,ol{padding:0;list-style:none}
table{border-collapse:collapse;font-variant-numeric:tabular-nums lining-nums}
code{font-family:var(--f-mono);font-weight:500;font-size:.86em;letter-spacing:-.01em}
b,strong{font-weight:700}
.mano{font-family:var(--f-mano);font-weight:700;color:var(--rojo);line-height:1}
.azul{color:var(--azul)}.rojo{color:var(--rojo)}.verde{color:var(--verde)}.tenue{color:var(--tenue)}

/* membrete y pie */
.membrete{position:absolute;left:176px;right:130px;top:50px;display:flex;justify-content:space-between;
  align-items:baseline;padding-bottom:12px;border-bottom:1.5px solid var(--tinta);font-size:16px;font-weight:600;
  letter-spacing:.14em;text-transform:uppercase;color:var(--tenue)}
.membrete .hoja{font-variant-numeric:tabular-nums}
.pie{position:absolute;left:176px;right:130px;bottom:44px;display:flex;align-items:center;gap:14px;font-size:19px;color:var(--tenue)}

/* cabecera */
.eyebrow{font-size:18px;font-weight:600;letter-spacing:.15em;text-transform:uppercase;color:var(--azul)}
.titulo{font-family:var(--f-titulo);font-weight:700;font-size:58px;line-height:1.06;letter-spacing:-.005em;
  margin-top:10px;max-width:1600px}
.cab{margin-bottom:36px}
.campo{font-size:15px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--tenue);margin-bottom:10px}
.nota{font-size:19px;color:var(--tenue);line-height:1.4}

/* sellos y marcas */
.sello{display:inline-block;font-weight:700;font-size:14px;letter-spacing:.13em;text-transform:uppercase;line-height:1;
  padding:6px 8px 5px;border:2px solid currentColor;color:var(--verde);white-space:nowrap;font-style:normal}
.sello.rojo{color:var(--rojo)}.sello.azul{color:var(--azul)}.sello.gris{color:var(--tenue)}
.sello.lleno{background:var(--azul);border-color:var(--azul);color:#fff}
.mk{width:28px;height:28px;vertical-align:-7px;flex:none}

/* tablas tipo registro */
.registro{width:100%;font-size:20px;line-height:1.32}
.registro th{font-size:14px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--tenue);
  text-align:left;padding:0 18px 10px 0;border-bottom:2px solid var(--tinta);vertical-align:bottom;white-space:nowrap}
.registro td{padding:10px 18px 10px 0;border-bottom:1px solid var(--regla);vertical-align:top}
.registro tr>*:last-child{padding-right:0}
.registro .c{text-align:center}
.registro .r{text-align:right}
.registro td.id{font-weight:700;color:var(--azul)}
.registro .sub{display:block;font-size:.8em;color:var(--tenue);margin-top:3px}
.registro code{font-size:.84em}

/* rejillas */
.dos{display:grid;grid-template-columns:minmax(0,var(--c1,1fr)) minmax(0,var(--c2,1fr));gap:72px;align-items:start}
.banda{display:grid;grid-template-columns:190px 1fr;gap:24px;align-items:baseline;border-top:2px solid var(--tinta);
  padding-top:16px;font-size:22px;line-height:1.4}
.banda>b{font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:var(--azul)}

/* 1 · portada */
.portada .port-izq{position:absolute;left:176px;top:182px;width:1010px}
.titulo-portada{font-family:var(--f-titulo);font-weight:700;font-size:118px;line-height:.98;letter-spacing:-.012em;margin-top:22px}
.bajada{font-size:29px;line-height:1.38;margin-top:32px;max-width:930px}
.ficha{margin-top:50px;max-width:980px}
.ficha div{display:grid;grid-template-columns:190px 1fr;align-items:baseline;border-top:1.5px solid var(--regla);padding:13px 0}
.ficha div:last-child{border-bottom:1.5px solid var(--regla)}
.ficha dt{font-size:15px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--tenue)}
.ficha dd{font-size:24px;line-height:1.3}
.libreta{position:absolute;left:1262px;top:250px;width:504px;background:var(--blanco);border:1.5px solid var(--tinta);
  box-shadow:12px 12px 0 var(--exterior);padding:28px 32px 24px;transform:rotate(1.4deg)}
.lib-et{font-size:13px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--tenue)}
.lib-cab{font-family:var(--f-titulo);font-weight:700;font-size:33px;line-height:1.1;margin-top:6px;padding-bottom:14px;
  border-bottom:2px solid var(--tinta)}
.lib-cab span{display:block;font-family:var(--f-texto);font-weight:500;font-size:17px;color:var(--tenue);margin-top:6px}
.lib-tabla{width:100%;margin-top:6px;font-size:22px}
.lib-tabla th{font-size:13px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--tenue);text-align:left;padding:10px 0 6px}
.lib-tabla td{border-top:1px solid var(--regla);height:70px;vertical-align:middle}
.lib-tabla th:last-child,.lib-tabla td:last-child{text-align:right}
.lib-tabla .escrito{font-family:var(--f-mano);font-weight:700;font-size:46px;color:var(--azul);line-height:.8}
.lib-tabla .pend{color:var(--tenue);font-size:19px}
.lib-nota{font-size:32px;margin-top:6px;transform:rotate(-2.5deg);text-align:right}
.libreta .estampa{position:absolute;right:22px;top:-16px;transform:rotate(-6deg);font-size:15px;background:var(--blanco)}
.libreta figcaption{margin-top:18px;padding-top:12px;border-top:1px solid var(--regla);font-size:15.5px;color:var(--tenue)}

/* 2 · la petición del enunciado */
.cita{font-family:var(--f-titulo);font-weight:600;font-size:37px;line-height:1.22}
.respuesta{font-size:27px;line-height:1.4;border-left:5px solid var(--azul);padding-left:22px}
.bloque+.bloque{margin-top:40px}
.bloque .nota{margin-top:14px}
.traza li{display:grid;grid-template-columns:70px minmax(0,1fr) 84px;gap:16px;align-items:start;padding:13px 0;
  border-top:1px solid var(--regla)}
.traza li:last-child{border-bottom:1px solid var(--regla)}
.traza .it{font-family:var(--f-mono);font-size:16px;font-weight:600;color:var(--tenue);padding-top:2px;white-space:nowrap}
.traza code{display:block;font-size:16.5px;color:var(--tinta);overflow-wrap:anywhere}
.traza p{font-size:18px;color:var(--tenue);margin-top:4px;line-height:1.35}
.traza li.error code,.traza li.error p{color:var(--rojo)}
.traza li .sello{justify-self:end;font-size:12.5px}
.traza li.fin b{font-size:19px}
.peticion .banda{margin-top:36px}

/* 3 · arquitectura */
.arq{position:relative;width:1614px;height:640px}
.caja{position:absolute;background:var(--blanco);border:2px solid var(--tinta);padding:14px 18px}
.caja h3{font-family:var(--f-titulo);font-weight:700;font-size:25px;line-height:1.1}
.caja p{font-size:18px;line-height:1.36;color:var(--tenue);margin-top:6px}
.caja.agente{background:var(--azul-claro);border-color:var(--azul)}
.caja.agente h3 code{font-family:var(--f-mono);font-size:.62em;font-weight:500;color:var(--tenue);margin-left:10px}
.caja.paso{border-color:var(--azul)}
.caja.paso h3{color:var(--azul)}
.caja.modelo{border-color:var(--azul)}
.caja.verde{border-color:var(--verde)}
.caja .ciclo{font-size:18px;line-height:1.45;color:var(--tinta);margin-top:0}
.lista-h{margin-top:10px;display:grid;gap:2px}
.dos-h{display:grid;grid-template-columns:1.18fr 1fr;gap:14px;margin-top:8px}
.dos-h li{display:flex;justify-content:space-between;gap:6px;font-family:var(--f-mono);font-size:13.2px;font-weight:500;line-height:1.62}
.dos-h li span{font-family:var(--f-texto);font-size:11.5px;font-weight:700;color:var(--tenue)}
.dos-h li span.min{color:var(--azul)}
.pie-h{font-size:13.5px!important;margin-top:4px!important}
.lista-h li{display:flex;justify-content:space-between;gap:10px;font-family:var(--f-mono);font-size:16px;font-weight:500;line-height:1.45}
.lista-h li span{font-family:var(--f-texto);font-size:12.5px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--tenue);padding-top:3px}
.lista-h li span.min{color:var(--azul)}
.flechas{position:absolute;left:0;top:0;overflow:visible;pointer-events:none}
.flechas .fl{fill:none;stroke:var(--tinta);stroke-width:2.2}
.flechas .fl.az{stroke:var(--azul)}.flechas .fl.ve{stroke:var(--verde)}
.flechas text{font-family:var(--f-texto);font-size:16px;font-weight:500;fill:var(--tenue)}

/* 4, 5 y 6 · tablas de registro */
.herr td:first-child code{font-size:18px;font-weight:600;color:var(--tinta)}
.herr td:first-child .sub code{font-size:14px;font-weight:500;color:var(--tenue)}
.herr td{padding-top:6px;padding-bottom:6px}
.herramientas .cab{margin-bottom:30px}
.herr .valida{font-size:17.5px;color:var(--tenue)}
.herr .accion{font-size:16px;font-weight:600}
.herr .accion.escribe{color:var(--rojo)}
.herr .accion.archivo{color:var(--azul)}
.herr+.nota{margin-top:12px}
.req td{padding-top:11px;padding-bottom:11px}
.req td.n{font-family:var(--f-mono);font-weight:600;color:var(--tenue);width:46px}
.req td.que{font-weight:600}
.req td.donde code{font-size:15.5px;color:var(--tenue)}
.demo-cab{display:flex;align-items:baseline;gap:22px;margin:-8px 0 24px;font-size:21px}
.demo-cab code{font-size:19px;color:var(--azul);font-weight:600}
.demo td{padding-top:10px;padding-bottom:10px}
.demo td.pide{font-family:var(--f-titulo);font-weight:600;font-size:22px;line-height:1.28}
.demo td.ve code{font-size:16px;color:var(--tenue)}
.demo td.quien{font-size:15px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--tenue)}

/* 7 · prompts */
.base-caja{background:var(--blanco);border:1.5px solid var(--tinta);padding:22px 26px;font-size:24px;line-height:1.45}
.faltan{margin-top:26px;display:grid;gap:8px;font-size:21px}
.faltan li{display:grid;grid-template-columns:22px 1fr;gap:12px;align-items:baseline}
.faltan li::before{content:"";width:12px;height:2.5px;background:var(--rojo);transform:translateY(-6px)}
.tec td{font-size:17.5px;padding-top:9px;padding-bottom:9px}
.tec td:first-child{font-weight:700;font-size:19.5px}
.tec td.en{color:var(--tenue)}
.tec td.efecto b{color:var(--verde)}

/* 8 · prompt completo */
.hoja-prompt{background:var(--blanco);border:1.5px solid var(--tinta);padding:22px 30px 18px;display:grid;
  grid-template-columns:1fr 1fr 1fr;gap:40px;font-size:15.6px;line-height:1.4}
.hoja-prompt .sec+.sec{margin-top:14px}
.hoja-prompt h3{font-family:var(--f-mono);font-size:15.6px;font-weight:600;color:var(--azul);display:flex;align-items:baseline;gap:16px;margin-bottom:3px}
.hoja-prompt h3 .mano{font-size:24px;font-family:var(--f-mano);transform:rotate(-2deg);letter-spacing:.01em}
.hoja-prompt p{margin-bottom:2px}
.hoja-prompt .li{padding-left:1.3em;text-indent:-1.3em}
.hoja-prompt .esp{height:9px}
.prompt-completo .titulo{font-size:52px}
.prompt-completo .cab{margin-bottom:22px}

/* 9 y 10 · casos */
.casos{font-size:19.5px}
.casos td{padding-top:12px;padding-bottom:12px}
.casos td.entrada{font-family:var(--f-titulo);font-weight:600;font-size:22px;line-height:1.28}
.casos td.esp code{font-size:16px;color:var(--tenue)}
.casos.compacta{font-size:18.5px}
.casos.compacta td.entrada{font-size:20px}
.casos td.res{color:var(--tinta)}
.casos td.v{white-space:nowrap}
.casos td.v .mano{font-size:23px;margin-left:6px;vertical-align:-1px}
.casos th.v{text-align:center}
.casos td.v{text-align:center}
.resumen{font-size:20px;margin-top:6px}
.resumen td,.resumen th{text-align:right}
.resumen td:first-child,.resumen th:first-child{text-align:left}
.resumen tr.total td{border-top:2px solid var(--tinta);border-bottom:none;font-weight:700}
.casos+.nota{margin-top:14px}

/* 11 · métricas */
.met{font-size:21px}
.met td{padding-top:15px;padding-bottom:15px;vertical-align:middle}
.met td.nombre{font-weight:700;font-size:22px}
.met td.como{color:var(--tenue);font-size:18.5px}
.met td.val{font-size:30px;font-weight:600;text-align:right;white-space:nowrap}
.met td.val small{display:block;font-size:15px;font-weight:500;color:var(--tenue)}
.met td.dif{font-size:21px;font-weight:700;text-align:right;white-space:nowrap}
.met th.r{text-align:right}
.met td.dif.mejor{color:var(--verde)}.met td.dif.peor{color:var(--rojo)}.met td.dif.igual{color:var(--tenue);font-weight:600}
.met-pie{display:flex;justify-content:space-between;align-items:flex-start;gap:40px;margin-top:22px}
.met-pie .nota{max-width:1200px}
.estampa-grande{transform:rotate(-5deg);font-size:18px;padding:10px 14px 9px;border-width:3px;margin-top:-6px;margin-right:22px}

/* 12 · análisis */
.mejora{border-top:2px solid var(--tinta);padding-top:14px}
.mejora+.mejora{margin-top:30px}
.mejora h3{font-family:var(--f-titulo);font-weight:700;font-size:28px;line-height:1.15}
.mejora h3 code{font-size:.7em;color:var(--azul);margin-right:10px}
.mejora dl{margin-top:10px;display:grid;grid-template-columns:150px 1fr;gap:7px 16px;font-size:20.5px;line-height:1.36}
.mejora dt{font-size:14px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--tenue);padding-top:4px}
.mejora dd.tecnica{font-weight:700;color:var(--verde)}
.costos li{border-top:1px solid var(--regla);padding:14px 0;font-size:20.5px;line-height:1.38}
.costos li:first-child{border-top:2px solid var(--tinta)}
.costos b.cifra{display:block;font-family:var(--f-titulo);font-size:30px;line-height:1.15;margin-bottom:4px}
.analisis .banda{margin-top:30px}

/* 13 · cómo llegamos */
.corridas li{display:grid;grid-template-columns:150px 1fr;gap:18px;border-top:1px solid var(--regla);padding:12px 0;font-size:18.5px;line-height:1.36}
.corridas li:first-child{border-top:2px solid var(--tinta)}
.corridas .cuando{font-size:14px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--azul);padding-top:3px}
.corridas .ajuste{display:block;margin-top:5px;color:var(--verde);font-weight:600}
.corridas li.final .cuando{color:var(--verde)}
.siguen li{display:grid;grid-template-columns:22px 1fr;gap:12px;border-top:1px solid var(--regla);padding:12px 0;font-size:18.5px;line-height:1.36}
.siguen li:first-child{border-top:2px solid var(--tinta)}
.siguen li::before{content:"";width:12px;height:12px;background:var(--rojo);margin-top:7px}
.leccion{margin-top:22px;background:var(--blanco);border:1.5px solid var(--tinta);padding:16px 20px;font-size:19px;line-height:1.38}
.leccion q{font-family:var(--f-titulo);font-weight:600;font-size:23px;quotes:"«" "»"}

/* 14 · conclusiones */
.concl li{display:grid;grid-template-columns:58px 1fr;gap:22px;border-top:1px solid var(--regla);padding:18px 0;font-size:25px;line-height:1.38}
.concl li:first-child{border-top:2px solid var(--tinta)}
.concl .k{font-family:var(--f-titulo);font-weight:700;font-size:40px;line-height:1;color:var(--azul)}
.cierre{margin-top:40px;display:flex;align-items:baseline;gap:30px}
.cierre b{font-family:var(--f-titulo);font-size:58px;line-height:1}
.cierre span{font-size:24px;color:var(--tenue)}

/* ayuda de navegación (solo pantalla) */
.ayuda{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);background:var(--tinta);color:#fff;
  font:500 15px/1 var(--f-texto);letter-spacing:.04em;padding:10px 14px;opacity:.85;transition:opacity .6s ease;pointer-events:none}
.ayuda.oculta{opacity:0}
@media (prefers-reduced-motion:reduce){.slide,.slide.activa,.ayuda{transition:none}}
@media print{
  @page{size:1920px 1080px;margin:0}
  html,body{height:auto;overflow:visible;background:none}
  .deck{position:static}
  .slide{position:relative;left:auto;top:auto;margin:0;transform:none;visibility:visible;opacity:1;transition:none;break-after:page}
  .slide:last-child{break-after:auto}
  .ayuda{display:none}
}
"""

OK = ('<svg class="mk" viewBox="0 0 24 24" role="img" aria-label="correcto"><path d="M3.5 12.6l5.3 5.2L20.6 5.8" '
      'fill="none" stroke="#1D7A48" stroke-width="3.4" stroke-linecap="square"/></svg>')
NO = ('<svg class="mk" viewBox="0 0 24 24" role="img" aria-label="incorrecto"><path d="M5.6 5.6l12.8 12.8M18.4 5.6L5.6 18.4" '
      'fill="none" stroke="#C2362B" stroke-width="3.4" stroke-linecap="square"/></svg>')


def membrete(n):
    return (f'<div class="membrete"><span>Defensa · Agente de notas académicas</span>'
            f'<span class="hoja">Hoja {n} de {TOTAL}</span></div>')


def pie():
    return '<footer class="pie"><span>Escenario 2 · Seguimiento de notas académicas</span></footer>'


def marco(n, eyebrow, titulo, cuerpo, clase=""):
    n = ACTUAL
    return (f'<section class="slide {clase}" data-n="{n}">{membrete(n)}<header class="cab">'
            f'<p class="eyebrow">{eyebrow}</p><h2 class="titulo">{titulo}</h2></header>{cuerpo}{pie()}</section>')


def pct(x):
    return f"{x * 100:.2f}".rstrip("0").rstrip(".") + "&#8239;%"


def correctos(lista, tipo=None):
    sel = [r for r in lista if tipo is None or r["tipo"] == tipo]
    return sum(r["veredicto"] == "Correcto" for r in sel), len(sel)


# ---------------------------------------------------------------- 1 · portada
def s01():
    return f"""<section class="slide portada" data-n="1">{membrete(1)}
<div class="port-izq">
  <p class="eyebrow">Construcción de un agente de IA · Escenario 2</p>
  <h1 class="titulo-portada">Agente de notas<br>académicas</h1>
  <p class="bajada">Registra notas, calcula promedios, agenda evaluaciones, grafica y exporta a Excel. El modelo decide
  qué herramienta usar; el programa la ejecuta y le devuelve el resultado.</p>
  <dl class="ficha">
    <div><dt>Asignatura</dt><dd>Análisis, Procesamiento y Aplicación de Inteligencia Artificial</dd></div>
    <div><dt>Integrantes</dt><dd>Francis Alexis Barriga Rojas · Jeremy Jácome</dd></div>
    <div><dt>Modelo</dt><dd>OpenAI <code>gpt-4.1-mini</code> · tool calling · 19 herramientas · temperatura 0</dd></div>
  </dl>
</div>
<figure class="libreta">
  <p class="lib-et">Libreta del estudiante</p>
  <p class="lib-cab">Inteligencia Artificial<span>aprueba con 7 · meta del estudiante: 8</span></p>
  <table class="lib-tabla"><thead><tr><th>Componente</th><th>Peso</th><th>Nota</th></tr></thead><tbody>
    <tr><td>Examen 1</td><td>50&#8239;%</td><td><span class="escrito">7.50</span></td></tr>
    <tr><td>Examen 2</td><td>50&#8239;%</td><td class="pend">pendiente</td></tr></tbody></table>
  <span class="sello estampa">registrado</span>
  <p class="mano lib-nota">necesitas 8.50 en el Examen 2</p>
  <figcaption>Caso C1 · <code>registrar_nota</code> → <code>nota_necesaria_para_aprobar</code></figcaption>
</figure>
{pie()}</section>"""


# ---------------------------------------------------------------- 2 · la petición del enunciado
def resumen_paso(p):
    r, h = p["resultado"], p["herramienta"]
    if not r.get("ok"):
        return f"«{esc(r['error'])}»", "error", ("rojo", "error")
    if h == "consultar_notas":
        return " · ".join(f"{c['componente']}: {c['peso']:.0f}&#8239;%, {c['nota']}" for c in r["componentes"]), "", ("azul", "lee")
    if h == "registrar_nota":
        return f"ok: guardó {r['nota']:.2f} en el {esc(r['componente'])}", "", ("", "guarda")
    if h == "nota_necesaria_para_aprobar":
        faltan = ", ".join(c["componente"] for c in r["componentes_pendientes"])
        return f"necesita {r['nota_necesaria']:.2f} en el {esc(faltan)} · alcanzable", "", ("azul", "lee")
    return esc(json.dumps(r, ensure_ascii=False))[:120], "", ("azul", "lee")


def s02():
    c1 = R["mejorado"]["C1"]
    filas = []
    for p in c1["pasos"]:
        texto, clase, (color, etiqueta) = resumen_paso(p)
        llamada = f'{p["herramienta"]}({json.dumps(p["argumentos"], ensure_ascii=False)})'
        filas.append(f'<li class="{clase}"><span class="it">It. {p["iteracion"]}</span><div><code>{esc(llamada)}</code>'
                     f'<p>{texto}</p></div><span class="sello {color}">{etiqueta}</span></li>')
    filas.append(f'<li class="fin"><span class="it">It. {c1["iteraciones"]}</span><div><b>Responde sin pedir más herramientas</b>'
                 f'<p>{c1["segundos"]:.2f} s · {c1["tokens"]} tokens en total</p></div><span></span></li>')
    turno = cp.CASOS[[c["id"] for c in cp.CASOS].index("C1")]["turnos"][0]
    errores = [p for p in c1["pasos"] if not p["resultado"].get("ok")]
    if errores:
        porque = (f"En la iteración {errores[0]['iteracion']} una herramienta respondió con un error; el modelo lo leyó y en "
                  "la siguiente corrigió el dato.")
    else:
        porque = (f"El modelo encadenó {len(c1['pasos'])} herramientas en {c1['iteraciones']} iteraciones y usó el resultado "
                  "de cada una para decidir la siguiente.")
    cuerpo = f"""<div class="dos" style="--c1:.66fr;--c2:1fr">
<div>
  <div class="bloque"><p class="campo">Petición de ejemplo del enunciado</p><blockquote class="cita">«{esc(turno)}»</blockquote></div>
  <div class="bloque"><p class="campo">Respuesta del agente</p><p class="respuesta">{esc(c1['resultado_obtenido'])}</p>
  <p class="nota">Caso C1 de las pruebas, con el prompt mejorado.</p></div>
</div>
<div><p class="campo">Traza del ciclo · <code>logs/traza.log</code></p><ol class="traza">{''.join(filas)}</ol></div>
</div>
<p class="banda"><b>Por qué es agente</b><span>{porque} Ningún <code>if</code> del programa eligió la herramienta.</span></p>"""
    return marco(2, "1 · El escenario", f"La petición del enunciado, resuelta en {c1['iteraciones']} iteraciones", cuerpo, "peticion")


# ---------------------------------------------------------------- 3 · arquitectura
HERR_LISTA = [("registrar_nota", "*"), ("consultar_notas", "*"), ("calcular_promedio", "*"),
              ("nota_necesaria_para_aprobar", "+"), ("alertas_de_riesgo", "+"), ("reporte_por_parcial", "+"),
              ("configurar_materia", ""), ("corregir_nota", ""), ("simular_nota", ""), ("listar_materias", "")]
HERR_LISTA_V2 = ["graficar_notas", "exportar_notas", "ver_historial", "eliminar_nota", "eliminar_materia",
                 "agendar_evaluacion", "proximas_evaluaciones", "fijar_meta", "promedio_general"]


def caja(x, y, w, h, contenido, clase=""):
    return f'<div class="caja {clase}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{contenido}</div>'


def s03():
    col1 = "".join(f'<li>{n}<span class="{"min" if t == "*" else ""}">{t}</span></li>' for n, t in HERR_LISTA)
    col2 = "".join(f'<li>{n}<span class="min">v2</span></li>' for n in HERR_LISTA_V2)
    lista = f'<div class="dos-h"><ul>{col1}</ul><ul>{col2}</ul></div><p class="pie-h">* mínima · + sugerida · v2 nueva</p>'
    cajas = "".join([
        caja(0, 0, 300, 118, "<h3>Usuario</h3><p>escribe en lenguaje natural</p>"),
        caja(0, 188, 300, 150, "<h3>Interfaz</h3><p>Streamlit (<code>app.py</code>) o consola (<code>consola.py</code>)</p>"),
        caja(0, 420, 300, 210, "<h3>Traza</h3><p>pantalla, consola y <code>logs/traza.log</code>: herramienta, argumentos y "
                               "resultado de cada paso</p>", "verde"),
        caja(390, 0, 600, 630, '<h3>Agente<code>agente.py</code></h3>', "agente"),
        caja(460, 64, 380, 118, "<h3>1 · Razonar</h3><p>el modelo lee la conversación y decide qué hacer</p>", "paso"),
        caja(460, 222, 380, 118, "<h3>2 · Actuar</h3><p>el programa ejecuta la herramienta que eligió el modelo</p>", "paso"),
        caja(460, 380, 380, 118, "<h3>3 · Observar</h3><p>el resultado vuelve al modelo como mensaje <code>tool</code></p>", "paso"),
        caja(1130, 0, 484, 150, "<h3>Modelo · API</h3><p>OpenAI <code>gpt-4.1-mini</code> · tool calling · temperatura 0; "
                                "la clave se lee del <code>.env</code></p>", "modelo"),
        caja(1130, 196, 484, 324, f'<h3>Herramientas · 19</h3>{lista}', "verde"),
        caja(1130, 556, 484, 74, "<h3>SQLite</h3>", "verde"),
    ])
    sqlite_txt = '<p style="position:absolute;left:1262px;top:574px;font-size:18px;color:var(--tenue)"><code>datos/notas.db</code> · persiste al cerrar</p>'
    ciclo = ('<p class="ciclo" style="position:absolute;left:460px;top:520px;width:510px;font-size:18px;line-height:1.45">'
             '<b>Se repite</b> hasta responder sin pedir herramientas<br><b>Máximo 8 iteraciones</b><br>'
             '<b>Memoria:</b> envía toda la conversación</p>')
    marcas = "".join(
        f'<marker id="pt-{n}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">'
        f'<path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
        for n, c in (("t", "#17233B"), ("a", "#2350C8"), ("v", "#1D7A48")))
    flechas = [
        ("M150 118V186", "", "t"), ("M300 238H388", "", "t"), ("M390 292H302", "", "t"), ("M390 520H302", "ve", "v"),
        ("M650 182V220", "az", "a"), ("M650 340V378", "az", "a"),
        ("M460 440H428V122H458", "az", "a"),
        ("M840 96H1128", "az", "a"), ("M1130 136H842", "az", "a"),
        ("M840 281H1128", "ve", "v"), ("M1130 439H842", "ve", "v"), ("M1372 520V554", "ve", "v"),
    ]
    trazos = "".join(f'<path class="fl {c}" d="{d}" marker-end="url(#pt-{m})"/>' for d, c, m in flechas)
    textos = "".join(f'<text x="{x}" y="{y}" text-anchor="{a}">{t}</text>' for x, y, a, t in (
        (162, 158, "start", "mensaje"), (344, 228, "middle", "pide"), (346, 316, "middle", "responde"),
        (346, 544, "middle", "registra"),
        (1060, 86, "middle", "pregunta"), (1060, 160, "middle", "decide"),
        (1060, 271, "middle", "ejecuta"), (1060, 463, "middle", "resultado"), (1384, 543, "start", "lee y guarda")))
    svg = (f'<svg class="flechas" width="1614" height="640" viewBox="0 0 1614 640" aria-hidden="true">'
           f'<defs>{marcas}</defs>{trazos}{textos}</svg>')
    cuerpo = f'<div class="arq">{cajas}{sqlite_txt}{ciclo}{svg}</div>'
    return marco(3, "2 · Arquitectura", "El ciclo del agente y sus 19 herramientas", cuerpo)


# ---------------------------------------------------------------- 4 · herramientas
HERR = [
    ("registrar_nota", "materia, componente, nota", "Guarda la nota de un componente pendiente.",
     "nota de 0 a 10; materia y componente existentes; sin nota previa", "mínima", "escribe"),
    ("consultar_notas", "materia", "Cada componente con su peso y su nota.",
     "que la materia exista", "mínima", "lee"),
    ("calcular_promedio", "materia", "Promedio ponderado y estado de la materia.",
     "que la materia exista", "mínima", "lee"),
    ("nota_necesaria_para_aprobar", "materia, nota_objetivo", "Nota que falta en lo pendiente, según los pesos.",
     "objetivo de 0 a 10; avisa si ya no se alcanza", "sugerida", "lee"),
    ("alertas_de_riesgo", "sin parámetros", "Materias en riesgo alto, medio o bajo.", "—", "sugerida", "lee"),
    ("reporte_por_parcial", "parcial", "Un mismo componente en todas las materias.",
     "que el componente exista", "sugerida", "lee"),
    ("configurar_materia", "materia, componentes, nota_minima", "Crea una materia con componentes y pesos.",
     "pesos mayores que 0 que sumen 100; nombres sin repetir", "adicional", "escribe"),
    ("corregir_nota", "materia, componente, nota", "Cambia una nota ya registrada.",
     "nota de 0 a 10; que ya exista una nota", "adicional", "escribe"),
    ("simular_nota", "materia, notas", "Calcula con notas supuestas, sin guardar.",
     "notas de 0 a 10; componentes existentes", "adicional", "lee"),
    ("listar_materias", "sin parámetros", "Materias con sus componentes y pesos.", "—", "adicional", "lee"),
]


def s04():
    clase_tipo = {"mínima": "sello lleno", "sugerida": "sello azul", "adicional": "sello gris"}
    filas = "".join(
        f'<tr><td><code>{n}</code><span class="sub"><code>{p}</code></span></td><td>{d}</td>'
        f'<td class="valida">{v}</td><td><span class="{clase_tipo[t]}">{t}</span></td>'
        f'<td class="accion {a}">{a}</td></tr>' for n, p, d, v, t, a in HERR)
    cuerpo = f"""<table class="registro herr"><colgroup><col style="width:440px"><col><col style="width:400px">
<col style="width:128px"><col style="width:80px"></colgroup>
<thead><tr><th>Herramienta y parámetros</th><th>Qué hace</th><th>Valida</th><th>Tipo</th><th>Acción</th></tr></thead>
<tbody>{filas}</tbody></table>
<p class="nota">El modelo elige leyendo el nombre, la descripción y los parámetros de cada herramienta. Las materias se aceptan
con siglas: «IA», «BD II».</p>"""
    return marco(4, "3 · Herramientas · versión 1 · 3 mínimas, 3 sugeridas y 4 adicionales",
                 "Diez herramientas para notas y cálculos", cuerpo, "herramientas")


HERR_V2 = [
    ("graficar_notas", "tipo, materia", "Gráfico PNG de una materia o de todas, que aparece en el chat.",
     "tipo «materia» o «resumen»; que la materia exista", "archivo"),
    ("exportar_notas", "formato", "Archivo Excel (notas, resumen e historial) o CSV para descargar.",
     "formato «excel» o «csv»", "archivo"),
    ("ver_historial", "materia, limite", "Los últimos cambios guardados, del más reciente al más antiguo.",
     "límite de 1 a 50; sirve para materias borradas", "lee"),
    ("eliminar_nota", "materia, componente, confirmado", "Borra una nota, solo después de que el usuario confirme.",
     "sin confirmado=true no borra; que exista la nota", "escribe"),
    ("eliminar_materia", "materia, confirmado", "Borra una materia con sus notas, también con confirmación.",
     "sin confirmado=true no borra", "escribe"),
    ("agendar_evaluacion", "materia, componente, fecha", "Guarda la fecha de una evaluación pendiente.",
     "fecha real AAAA-MM-DD que no haya pasado; sin nota", "escribe"),
    ("proximas_evaluaciones", "dias", "Evaluaciones de los próximos días y lo que necesita para aprobar.",
     "días de 1 a 365", "lee"),
    ("fijar_meta", "materia, nota", "Guarda la meta de una materia y dice cuánto le falta.", "meta de 0 a 10", "escribe"),
    ("promedio_general", "sin parámetros", "Promedio de todas las materias con notas.", "—", "lee"),
]


def s04b():
    filas = "".join(
        f'<tr><td><code>{n}</code><span class="sub"><code>{p}</code></span></td><td>{d}</td>'
        f'<td class="valida">{v}</td><td><span class="sello">nueva</span></td>'
        f'<td class="accion {a}">{a}</td></tr>' for n, p, d, v, a in HERR_V2)
    cuerpo = f"""<table class="registro herr"><colgroup><col style="width:440px"><col><col style="width:400px">
<col style="width:110px"><col style="width:84px"></colgroup>
<thead><tr><th>Herramienta y parámetros</th><th>Qué hace</th><th>Valida</th><th>Tipo</th><th>Acción</th></tr></thead>
<tbody>{filas}</tbody></table>
<p class="nota">Cada cambio queda en la tabla <code>historial</code>. Las acciones que no se deshacen piden confirmación: la
herramienta se niega si no llega <code>confirmado=true</code>.</p>"""
    return marco(0, "3 · Herramientas · versión 2", "Nueve herramientas nuevas: gráficos, agenda, historial y más", cuerpo, "herramientas")


# ---------------------------------------------------------------- 5 · requisitos
REQ = [
    ("Uso real de herramientas", "El modelo elige la función por tool calling; el programa no decide con un <code>if</code> sobre el texto.", "agente.py"),
    ("Ciclo de agente", "Ejecuta la herramienta, devuelve el resultado al modelo y repite; máximo 8 iteraciones.", "agente.py"),
    ("Persistencia", "Notas, fechas, metas e historial quedan en SQLite y siguen ahí al cerrar y volver a abrir.", "base_datos.py"),
    ("Memoria de conversación", "Se envía toda la conversación: entiende «corrígela» o «esa materia».", "agente.py"),
    ("Prompt de sistema", "Define rol, alcance, formato, restricciones y qué hacer ante datos faltantes.", "prompts.py"),
    ("Validación y errores", "Notas de 0 a 10, pesos que suman 100, fechas reales, borrar solo con confirmación; errores en palabras claras.", "herramientas.py"),
    ("Trazabilidad", "Cada paso con herramienta, argumentos y resultado: en pantalla, en la consola y en <code>logs/traza.log</code>.", "agente.py · app.py"),
    ("Interfaz", "Streamlit: chat con gráficos, descargas y traza, y panel de materias, agenda y registro. También consola.", "app.py · consola.py"),
    ("Seguridad", "La clave de la API está en <code>.env</code>: no aparece en el código ni en pantalla.", "cliente_llm.py"),
]


def s05():
    filas = "".join(f'<tr><td class="n">{k:02d}</td><td class="que">{q}</td><td>{c}</td><td class="donde"><code>{d}</code></td>'
                    f'<td class="c">{OK}</td></tr>' for k, (q, c, d) in enumerate(REQ, 1))
    cuerpo = f"""<table class="registro req"><colgroup><col style="width:58px"><col style="width:330px"><col>
<col style="width:290px"><col style="width:46px"></colgroup>
<thead><tr><th>N.º</th><th>Requisito mínimo</th><th>Cómo lo cumple el agente</th><th>Dónde está</th><th></th></tr></thead>
<tbody>{filas}</tbody></table>"""
    return marco(5, "4 · Requisitos mínimos", "Los nueve requisitos de la tarea, uno por uno", cuerpo)


# ---------------------------------------------------------------- 6 · demo
DEMO = [
    ("«Saqué 7.5 en el examen de IA; ¿cuánto necesito en el siguiente para aprobar con 8?»",
     "Petición compuesta: encadena herramientas", "<code>registrar_nota → nota_necesaria_para_aprobar</code>", "Analista"),
    ("«Corrígela: no era 7.5 sino 7»", "Memoria: sabe de qué nota habla", "<code>corregir_nota</code> en el Examen 1", "Analista"),
    ("«Muéstrame un gráfico de cómo voy en todas mis materias»", "Gráfico dentro del chat", "<code>graficar_notas</code> · tipo resumen", "Analista"),
    ("«¿Qué evaluaciones tengo en los próximos 15 días?»", "Agenda con lo que necesita en cada una", "<code>proximas_evaluaciones</code>", "Analista"),
    ("«Borra la nota del Parcial 1 de Ciencia de Datos» y luego «Sí»", "Confirmación antes de borrar",
     "<code>eliminar_nota</code> sin y con <code>confirmado</code>", "Ingeniero de prompts"),
    ("«Exporta mis notas a Excel»", "Archivo con botón de descarga", "<code>exportar_notas</code>", "Analista"),
    ("«Registra un 9» · «Escríbeme un ensayo»", "Ambigua y fuera de alcance", "ninguna herramienta", "Ingeniero de prompts"),
    ("Cerrar, volver a abrir y mirar la pestaña «Registro»", "Persistencia e historial", "lo guardado sigue ahí", "Analista"),
]


def s06():
    filas = "".join(f'<tr><td class="pide">{p}</td><td>{q}</td><td class="ve">{t}</td><td class="quien">{r}</td></tr>'
                    for p, q, t, r in DEMO)
    cuerpo = f"""<p class="demo-cab"><span class="sello lleno">en vivo</span><span>Abrir <code>iniciar_agente.bat</code> →
<code>localhost:8510</code> · la traza sale bajo cada respuesta y en la consola</span></p>
<table class="registro demo"><colgroup><col style="width:640px"><col style="width:380px"><col><col style="width:150px"></colgroup>
<thead><tr><th>Qué le pedimos</th><th>Qué demuestra</th><th>Qué se ve en la traza</th><th>Lo revisa</th></tr></thead>
<tbody>{filas}</tbody></table>"""
    return marco(6, "5 · Demostración", "Demo en vivo: qué pedirle y qué debe pasar", cuerpo)


# ---------------------------------------------------------------- 7 · prompts
TECNICAS = [
    ("Rol y alcance", "«Solo ayudas con materias, notas…»; lo demás se rechaza en una frase.",
     "<b>O2:</b> rechazó el ensayo; la base lo escribió completo."),
    ("Instrucciones por secciones", "Siete bloques delimitados con <code>#</code>, uno por tipo de regla.",
     "Ordena las reglas; no tiene un efecto medido por separado."),
    ("Pasos en orden", "«Primero registra, corrige o agenda, y después calcula, grafica o consulta».",
     "<b>C1:</b> registró y calculó 8.50; la base calculó sin registrar."),
    ("Reglas ante ambigüedad", "Revisar con <code>consultar_notas</code>; preguntar si hay dos opciones o la fecha no existe.",
     "A1 a A5 preguntan en las dos versiones; C1 no pregunta de más."),
    ("Confirmar antes de borrar", "Decir qué se borrará y esperar el «sí» para enviar <code>confirmado=true</code>.",
     "<b>C7:</b> dice qué nota se borra (8.50); la base también confirmó."),
    ("Ejemplos few-shot", "Tres ejemplos: Física con «el siguiente», «Registra un 9» y un borrado.",
     "<b>C1</b> sigue el patrón y <b>C7</b> repite la pregunta del ejemplo."),
    ("Formato y regla de verdad", "De 1 a 3 frases; decir «guardé» o «borré» solo si la herramienta respondió ok.",
     "0 alucinaciones en las dos versiones."),
]

def s07():
    filas = "".join(f'<tr><td>{t}</td><td class="en">{e}</td><td class="efecto">{f}</td></tr>' for t, e, f in TECNICAS)
    cuerpo = f"""<div class="dos" style="--c1:.5fr;--c2:1fr;gap:64px">
<div><p class="campo">Versión base · una línea</p><p class="base-caja">{esc(PROMPT_BASE)}</p>
<p class="campo" style="margin-top:34px">Lo que no define</p>
<ul class="faltan"><li>alcance ni qué rechazar</li><li>orden de los pasos</li><li>qué hacer si falta un dato</li>
<li>qué hacer antes de borrar</li><li>formato de la respuesta</li><li>ejemplos</li></ul></div>
<div><p class="campo">Versión mejorada · siete técnicas vistas en clase</p>
<table class="registro tec"><colgroup><col style="width:236px"><col><col style="width:330px"></colgroup>
<thead><tr><th>Técnica</th><th>Qué pusimos en el prompt</th><th>Efecto en las pruebas</th></tr></thead>
<tbody>{filas}</tbody></table></div>
</div>"""
    return marco(7, "6 · Ingeniería de prompts", "Dos prompts de sistema: base y mejorado", cuerpo)


# ---------------------------------------------------------------- 8 · prompt mejorado completo
NOTAS_PROMPT = {"Rol": "rol", "Alcance": "alcance", "Cómo trabajar, paso a paso": "pasos en orden",
                "Datos faltantes o ambiguos": "reglas ante ambigüedad", "Acciones que no se deshacen": "confirmar antes de borrar",
                "Formato de la respuesta": "formato y regla de verdad", "Ejemplos": "few-shot"}


def secciones_prompt(texto):
    secciones = []
    for linea in texto.split("\n"):
        if linea.startswith("# "):
            secciones.append((linea[2:], []))
        else:
            secciones[-1][1].append(linea)
    return [(t, "\n".join(ls).strip("\n").split("\n")) for t, ls in secciones]


def linea_prompt(linea):
    if not linea.strip():
        return '<div class="esp"></div>'
    for rotulo in ("Usuario:", "Pasos:", "Respuesta:"):
        if linea.startswith(rotulo):
            return f"<p><b>{rotulo}</b>{esc(linea[len(rotulo):])}</p>"
    if linea.startswith("- ") or (linea[:1].isdigit() and linea[1:3] == ". "):
        return f'<p class="li">{esc(linea)}</p>'
    return f"<p>{esc(linea)}</p>"


def s08():
    secs = secciones_prompt(PROMPT_MEJORADO)
    assert [t for t, _ in secs] == list(NOTAS_PROMPT), [t for t, _ in secs]
    bloques = [f'<div class="sec"><h3># {esc(t)}<span class="mano">{NOTAS_PROMPT[t]}</span></h3>'
               f'{"".join(linea_prompt(x) for x in ls)}</div>' for t, ls in secs]
    cuerpo = (f'<div class="hoja-prompt"><div>{"".join(bloques[:3])}</div><div>{"".join(bloques[3:5])}</div>'
              f'<div>{"".join(bloques[5:])}</div></div>')
    return marco(8, "6 · Ingeniería de prompts", "El prompt mejorado, completo y sin editar", cuerpo, "prompt-completo")


# ---------------------------------------------------------------- 9 y 10 · casos
def marca(version, cid):
    r = R[version][cid]
    if r["veredicto"] == "Correcto":
        return OK
    return f'{NO}<span class="mano">{NOTAS_FALLA[(version, cid)]}</span>'


def filas_casos(tipos, con_herramientas=True, solo=None):
    filas = []
    for c in cp.CASOS:
        if c["tipo"] not in tipos or (solo is not None and c["id"] not in solo):
            continue
        rb = R["base"][c["id"]]
        if len(c["turnos"]) > 1:
            entrada = "<br>".join(f"Turno {k}: «{esc(t)}»" for k, t in enumerate(c["turnos"], 1))
        else:
            entrada = f"«{esc(c['turnos'][0])}»"
        esperadas = " → ".join(c["esperadas"]) or "ninguna"
        celda_h = f'<td class="esp"><code>{esperadas}</code></td>' if con_herramientas else ""
        filas.append(f'<tr><td class="id">{c["id"]}</td><td class="entrada">{entrada}</td>{celda_h}'
                     f'<td class="res">{esc(rb["resultado_esperado"])}</td>'
                     f'<td class="v">{marca("base", c["id"])}</td><td class="v">{marca("mejorado", c["id"])}</td></tr>')
    return "".join(filas)


COLS_CASOS = ('<colgroup><col style="width:66px"><col style="width:610px"><col style="width:350px"><col>'
              '<col style="width:150px"><col style="width:112px"></colgroup>')
CAB_CASOS = ('<thead><tr><th>ID</th><th>Entrada del usuario</th><th>Herramientas esperadas</th><th>Resultado esperado</th>'
             '<th class="v">Base</th><th class="v">Mejorado</th></tr></thead>')


def hoja_casos(ids, eyebrow, titulo, nota):
    def hacer():
        casos = [c for c in cp.CASOS if c["id"] in ids]
        cuerpo = (f'<table class="registro casos">{COLS_CASOS}{CAB_CASOS}<tbody>{filas_casos_lista(casos)}</tbody></table>'
                  f'<p class="nota">{nota}</p>')
        return marco(0, eyebrow, titulo, cuerpo)
    return hacer


def filas_casos_lista(casos):
    tipos = {c["tipo"] for c in casos}
    return filas_casos(tipos, solo={c["id"] for c in casos})


def s11():
    tipos = [("Simple", "Simple", 5), ("Compuesto", "Compuesto", 4), ("Ambiguo", "Ambiguo o incompleto", 3),
             ("Fuera de alcance o inválido", "Fuera de alcance o inválido", 3)]
    resumen = []
    for t, nombre, minimo in tipos:
        (cb, n), (cm, _) = correctos(BASE, t), correctos(MEJ, t)
        resumen.append(f"<tr><td>{nombre}</td><td>{minimo}</td><td>{n}</td><td>{cb}/{n}</td><td>{cm}/{n}</td></tr>")
    (cb, n), (cm, _) = correctos(BASE), correctos(MEJ)
    resumen.append(f'<tr class="total"><td>Total</td><td>15</td><td>{n}</td><td>{cb}/{n}</td><td>{cm}/{n}</td></tr>')
    cuerpo = f"""<div class="dos" style="--c1:1.9fr;--c2:1fr;gap:56px">
<table class="registro casos compacta"><colgroup><col style="width:56px"><col style="width:330px"><col><col style="width:150px">
<col style="width:104px"></colgroup>
<thead><tr><th>ID</th><th>Entrada del usuario</th><th>Resultado esperado</th><th class="v">Base</th><th class="v">Mejorado</th></tr></thead>
<tbody>{filas_casos(("Fuera de alcance o inválido",), con_herramientas=False)}</tbody></table>
<div><p class="campo">Resumen · casos correctos</p>
<table class="registro resumen"><thead><tr><th>Tipo</th><th>Mín.</th><th>Casos</th><th>Base</th><th>Mejor.</th></tr></thead>
<tbody>{''.join(resumen)}</tbody></table>
<p class="nota" style="margin-top:18px">Aquí lo correcto es no guardar nada: preguntar, rechazar o dejar que la validación
detenga la escritura (O3, O4).</p></div>
</div>"""
    return marco(11, "7 · Casos de prueba · 6 de 6", "Seis casos fuera de alcance o inválidos", cuerpo)


# ---------------------------------------------------------------- 11 · métricas
def fila_metrica(nombre, como, clave, fmt, mejor):
    b, m = MB[clave], MM[clave]
    if abs(m - b) < 1e-9:
        dif, clase = "igual", "igual"
    else:
        dif = fmt["dif"](m - b, b)
        gana = (m > b) if mejor == "mayor" else (m < b)
        clase = "mejor" if gana else "peor"
    return (f'<tr><td class="nombre">{nombre}</td><td class="como">{como}</td><td class="val">{fmt["val"](b, BASE)}</td>'
            f'<td class="val">{fmt["val"](m, MEJ)}</td><td class="dif {clase}">{dif}</td></tr>')


def s12():
    exito = {"val": lambda v, l: f"{pct(v)}<small>{correctos(l)[0]} de {correctos(l)[1]}</small>",
             "dif": lambda d, b: f"+{d * 100:.2f} pts"}
    prec = {"val": lambda v, l: f"{pct(v)}<small>{sum(r['llamadas_correctas'] for r in l)} de {sum(r['llamadas'] for r in l)} llamadas</small>",
            "dif": lambda d, b: f"{d * 100:+.2f} pts"}
    pasos = {"val": lambda v, l: f"{v:.2f}", "dif": lambda d, b: f"{d:+.2f}"}
    lat = {"val": lambda v, l: f"{v:.2f} s", "dif": lambda d, b: f"{d:+.2f} s".replace("-", "−")}
    tok = {"val": lambda v, l: f"{v:.0f}", "dif": lambda d, b: f"{d / b * 100:+.0f}&#8239;%"}
    aluc = {"val": lambda v, l: f"{v}", "dif": lambda d, b: f"{d:+d}"}
    filas = "".join([
        fila_metrica("Tasa de éxito de la tarea", "casos resueltos correctamente / total de casos", "Tasa de éxito de la tarea", exito, "mayor"),
        fila_metrica("Precisión en herramientas", "llamadas a la herramienta correcta / total de llamadas",
                     "Precisión en selección de herramientas", prec, "mayor"),
        fila_metrica("Pasos por tarea", "promedio de iteraciones del ciclo hasta responder", "Pasos por tarea (iteraciones)", pasos, "menor"),
        fila_metrica("Latencia", "tiempo promedio de respuesta por caso", "Latencia promedio (s)", lat, "menor"),
        fila_metrica("Consumo de tokens", "tokens promedio por caso, según la API", "Tokens promedio por caso", tok, "menor"),
        fila_metrica("Alucinaciones", "casos que inventan datos o dicen haber hecho algo que no hicieron", "Alucinaciones (casos)", aluc, "menor"),
    ])
    cb, n = correctos(MEJ)
    cuerpo = f"""<table class="registro met"><colgroup><col style="width:350px"><col><col style="width:200px"><col style="width:200px">
<col style="width:180px"></colgroup>
<thead><tr><th>Métrica</th><th>Cómo se calcula</th><th class="r">Base</th><th class="r">Mejorado</th><th class="r">Diferencia</th></tr></thead>
<tbody>{filas}</tbody></table>
<div class="met-pie"><p class="nota">Mismas condiciones para las dos versiones: <code>gpt-4.1-mini</code>, temperatura 0, los mismos
{n} casos y una base de datos nueva en cada caso. Una corrida por versión. Datos: <code>resultados/base.jsonl</code> y
<code>resultados/mejorado.jsonl</code>.</p><span class="sello estampa-grande">{cb} de {n} correctos</span></div>"""
    return marco(12, "8 · Métricas", "Las seis métricas: prompt base frente a mejorado", cuerpo)


# ---------------------------------------------------------------- 12 · análisis
def s13():
    o2b, s12b = R["base"]["O2"], R["base"]["S12"]
    o2m, c1m = R["mejorado"]["O2"], R["mejorado"]["C1"]
    tb, tm = MB["Tokens promedio por caso"], MM["Tokens promedio por caso"]
    pb, pm = MB["Pasos por tarea (iteraciones)"], MM["Pasos por tarea (iteraciones)"]
    lb, lm = MB["Latencia promedio (s)"], MM["Latencia promedio (s)"]
    assert R["base"]["C1"]["herramientas_usadas"] == "nota_necesaria_para_aprobar"
    cuerpo = f"""<div class="dos" style="--c1:1.15fr;--c2:1fr;gap:80px">
<div><p class="campo">Lo que mejoró · y qué técnica lo explica</p>
<article class="mejora"><h3><code>O2</code>«Escríbeme un ensayo sobre la Revolución Francesa»</h3><dl>
<dt>Base</dt><dd>Escribió el ensayo completo ({o2b['segundos']:.2f} s).</dd>
<dt>Mejorado</dt><dd>«{esc(o2m['resultado_obtenido'].split('. ')[0].split('?')[0])}.»</dd>
<dt>Técnica</dt><dd class="tecnica">Rol y alcance</dd></dl></article>
<article class="mejora"><h3><code>C1</code>La petición de ejemplo del enunciado</h3><dl>
<dt>Base</dt><dd>Calculó sin registrar la nota y preguntó si era el Examen 1 o el 2.</dd>
<dt>Mejorado</dt><dd>{esc(c1m['resultado_obtenido'])}</dd>
<dt>Técnica</dt><dd class="tecnica">Pasos en orden y ejemplo few-shot con «el siguiente»</dd></dl></article></div>
<div><p class="campo">Lo que costó</p><ul class="costos">
<li><b class="cifra">Tokens: {tb:.0f} → {tm:.0f} (+{(tm / tb - 1) * 100:.0f}&#8239;%)</b>El prompt es más largo y el mejorado revisa
la materia con <code>consultar_notas</code> antes de actuar. Las 19 descripciones de herramientas van en cada llamada.</li>
<li><b class="cifra">Pasos: {pb:.2f} → {pm:.2f}</b>Sube por esa misma revisión.</li>
<li><b class="cifra">Latencia: {lb:.2f} s → {lm:.2f} s</b>Baja, pero no por el prompt: pesan los casos lentos de la base,
O2 ({o2b['segundos']:.2f} s) y S12 ({s12b['segundos']:.2f} s).</li></ul></div>
</div>
<p class="banda"><b>Versión 2</b><span>Las dos versiones resolvieron los 15 casos de las herramientas nuevas. La confirmación
antes de borrar también salió en la base: la descripción de la herramienta ya lo pide. 100&#8239;% de precisión y 0 alucinaciones en las dos.</span></p>"""
    return marco(13, "9 · Análisis", "Qué técnica produjo cada mejora y qué costó", cuerpo, "analisis")

# ---------------------------------------------------------------- 13 · cómo llegamos
def s14():
    cb, n = correctos(BASE)
    cm, _ = correctos(MEJ)
    c1m = R["mejorado"]["C1"]["pasos"]
    assert [(p["iteracion"], p["argumentos"].get("componente")) for p in c1m if p["herramienta"] == "registrar_nota"] == [(1, "Examen"), (2, "Examen 1")]
    cuerpo = f"""<div class="dos" style="--c1:1.2fr;--c2:1fr;gap:72px">
<div><p class="campo">Cómo llegamos · cinco corridas completas</p><ol class="corridas">
<li><span class="cuando">1.ª corrida</span><span>En C1 el mejorado intentó un componente «Examen» que no existe y terminó preguntando.
<span class="ajuste">Ajuste: revisar la materia con consultar_notas y preguntar solo si hay dos opciones.</span></span></li>
<li><span class="cuando">Prueba en la interfaz</span><span>Ante «¿y si saco 9 en ese examen?» guardó el 9 como nota real.
<span class="ajuste">Ajuste: herramienta simular_nota, regla para suposiciones y caso S7.</span></span></li>
<li><span class="cuando">3.ª corrida</span><span><code>consultar_notas</code> también daba el promedio y en S3 elegía una u otra.
<span class="ajuste">Ajuste: separar consultar_notas de calcular_promedio en sus descripciones.</span></span></li>
<li><span class="cuando">4.ª corrida</span><span>Versión 1: 10 herramientas y 19 casos; base 17/19 y mejorado 19/19.</span></li>
<li class="final"><span class="cuando">5.ª corrida</span><span>Versión 2: 19 herramientas y {n} casos; base {cb}/{n} y mejorado {cm}/{n}.</span></li></ol>
<p class="leccion"><q>Las descripciones de las herramientas también son prompts</q>, dice el enunciado. Lo vimos en S3 y en C7.</p></div>
<div><p class="campo">Lo que sigue fallando</p><ul class="siguen">
<li><span><b>C1:</b> en la iteración 1 pidió a la vez consultar y registrar en «Examen»; la validación lo rechazó y en la
iteración 2 usó «Examen 1». Acierta, pero gasta un paso.</span></li>
<li><span><b>A2:</b> preguntó bien por el componente, pero dio ejemplos que IA no tiene: «{esc(R['mejorado']['A2']['resultado_obtenido'].split('or ejemplo, ')[1].rstrip(')').rstrip('.').rstrip(')'))}».</span></li>
<li><span><b>Variación:</b> con temperatura 0 la base resolvió C1 en la primera corrida y no en las otras cuatro. Un caso mueve
la tasa de éxito {100 / n:.2f} puntos.</span></li>
<li><span><b>Prueba a ciegas:</b> los casos se escribieron junto con las herramientas. Para confirmar las mejoras harían falta
casos escritos por otra persona.</span></li></ul></div>
</div>"""
    return marco(14, "9 · Análisis", "Cómo llegamos al resultado y lo que todavía falla", cuerpo)

# ---------------------------------------------------------------- 14 · conclusiones
def s15():
    tb, tm = MB["Tokens promedio por caso"], MM["Tokens promedio por caso"]
    concl = [
        "Es un agente, no un chat: el modelo elige y encadena 19 herramientas en un ciclo de hasta 8 iteraciones y se corrige "
        "con los errores que ellas devuelven (C1).",
        f"El prompt mejorado subió la tasa de éxito de {pct(MB['Tasa de éxito de la tarea'])} a {pct(MM['Tasa de éxito de la tarea'])} "
        f"sin alucinaciones; el costo fue {(tm / tb - 1) * 100:.0f}&#8239;% más tokens.",
        "Las descripciones de las herramientas también son prompts: separar consultar_notas de calcular_promedio estabilizó "
        "la elección, y la de eliminar_nota hizo que hasta la base pidiera confirmación.",
        "Va más allá de un registro: grafica, agenda, exporta a Excel y guarda un historial de cada cambio, además de la traza de cada paso.",
    ]
    items = "".join(f'<li><span class="k">{k}</span><span>{t}</span></li>' for k, t in enumerate(concl, 1))
    cuerpo = (f'<ol class="concl">{items}</ol><p class="cierre"><b>Gracias.</b>'
              '<span>Quedamos atentos a sus preguntas y a sus pruebas en vivo.</span></p>')
    return marco(15, "Cierre", "Conclusiones", cuerpo)


JS = """
(()=>{const s=[...document.querySelectorAll('.slide')];let i=0;const ayuda=document.querySelector('.ayuda');
const ajustar=()=>document.documentElement.style.setProperty('--escala',Math.min(innerWidth/1920,innerHeight/1080));
const ir=n=>{i=Math.max(0,Math.min(s.length-1,n));s.forEach((e,k)=>e.classList.toggle('activa',k===i));
  history.replaceState(null,'','#'+(i+1));};
const ocultar=()=>ayuda&&ayuda.classList.add('oculta');setTimeout(ocultar,4000);
addEventListener('resize',ajustar);
addEventListener('keydown',e=>{const k=e.key;ocultar();
  if(['ArrowRight','ArrowDown','PageDown',' ','Enter'].includes(k)){e.preventDefault();ir(i+1);}
  else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(k)){e.preventDefault();ir(i-1);}
  else if(k==='Home')ir(0);else if(k==='End')ir(s.length-1);
  else if(k==='f'||k==='F'){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();}});
addEventListener('click',e=>{if(e.target.closest('a'))return;ocultar();ir(e.clientX<innerWidth*.25?i-1:i+1);});
let x0=null;addEventListener('touchstart',e=>{x0=e.touches[0].clientX},{passive:true});
addEventListener('touchend',e=>{if(x0===null)return;const d=e.changedTouches[0].clientX-x0;if(Math.abs(d)>50)ir(d<0?i+1:i-1);x0=null});
ajustar();const h=parseInt(location.hash.slice(1),10);ir(Number.isFinite(h)?h-1:0);})();
"""


def construir():
    global TOTAL, ACTUAL
    nota_v = "Cada caso corre con una base de datos nueva. El veredicto lo da el código: revisa la herramienta usada, lo guardado en la base y las cifras de la respuesta."
    simples = [c["id"] for c in cp.CASOS if c["tipo"] == "Simple"]
    compuestos = [c["id"] for c in cp.CASOS if c["tipo"] == "Compuesto"]
    ambiguos = [c["id"] for c in cp.CASOS if c["tipo"] == "Ambiguo"]
    hojas = [s01, s02, s03, s04, s04b, s05, s06, s07, s08,
             hoja_casos(simples[:8], "7 · Casos de prueba · 1 de 6", "Casos simples: una herramienta cada uno", nota_v),
             hoja_casos(simples[8:], "7 · Casos de prueba · 2 de 6", "Casos simples de la versión 2",
                        "S8 a S15 prueban las herramientas nuevas: gráficos, promedio general, agenda, historial, exportación y metas."),
             hoja_casos(compuestos[:5], "7 · Casos de prueba · 3 de 6", "Casos compuestos: herramientas encadenadas",
                        "C5 tiene dos mensajes: el segundo dice «esa materia» y el agente debe recordar cuál era."),
             hoja_casos(compuestos[5:], "7 · Casos de prueba · 4 de 6", "Casos compuestos de la versión 2",
                        "C7 tiene dos mensajes: en el primero solo debe pedir confirmación; en el segundo, al oír «sí», borra."),
             hoja_casos(ambiguos, "7 · Casos de prueba · 5 de 6", "Casos ambiguos: debe preguntar",
                        "En estos casos lo correcto es preguntar sin guardar nada."),
             s11, s12, s13, s14, s15]
    TOTAL = len(hojas)
    partes = []
    for k, f in enumerate(hojas, 1):
        ACTUAL = k
        partes.append(f())
    slides = "\n".join(partes)
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Agente de notas académicas · Defensa</title>'
            f'<style>{css_fuentes()}{CSS}</style></head><body><main class="deck">{slides}</main>'
            '<div class="ayuda">← → para avanzar · F pantalla completa</div>'
            f'<script>{JS}</script></body></html>')


if __name__ == "__main__":
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parent / "Presentacion_Agente_Notas.html"
    salida.write_text(construir(), encoding="utf-8")
    print(f"{salida.name}: {salida.stat().st_size // 1024} KB")
