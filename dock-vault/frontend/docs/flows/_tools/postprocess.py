#!/usr/bin/env python3
"""Post-proceso del tablero generado por flow-review (build_canvas.py).

1. MOVIMIENTO LIBRE: el motor limita el arrastre de cada pantalla a x∈[15, 2650] e y∈[100, 5300], de modo que en
   tableros grandes una pantalla «se atoraba» y no se podía mover hacia un lado. Aquí se quita ese tope (mínimo 0)
   y el lienzo crece solo: la superficie desplazable se agranda 2200 px más allá de la pantalla más lejana.
2. --artifact: versión para el visor de Artefactos de Claude (quita descargas, impresión y publicación; añade
   un «Copy feedback» con respaldo en un diálogo).

Uso: postprocess.py <entrada.html> <salida.html> [--artifact]   (ARTIFACT_TITLE = título del artefacto)
"""
import os
import re
import sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
artifact = "--artifact" in sys.argv
html = src.read_text(encoding="utf-8")

# ---- 1) movimiento libre ----------------------------------------------------------------------
CLAMP = "p.x=Math.max(15,Math.min(2650,drag.ox+dx));p.y=Math.max(100,Math.min(5300,drag.oy+dy));"
assert html.count(CLAMP) == 1, "no se encontró el tope de arrastre del motor (¿cambió el motor? revisar la guía de flow-review §1)"
html = html.replace(CLAMP, "p.x=Math.max(0,drag.ox+dx);p.y=Math.max(0,drag.oy+dy);growSurface();")

m = re.search(r'"canvas": \{"width": (\d+), "height": (\d+)\}', html)
assert m, "no se encontró el tamaño del lienzo"
W0, H0 = int(m[1]), int(m[2])
assert html.count(f"{W0}px") >= 6 and html.count(f"({W0}*scale)") == 1 and html.count(f"({H0}*scale)") == 1, "tamaño del lienzo en lugares inesperados"
# todas las medidas fijas del lienzo pasan a variables que crecen con las pantallas
html = html.replace(f"width:{W0}px", "width:var(--W)").replace(f"height:{H0}px", "height:var(--H)")
html = html.replace(f"({W0}*scale)", "(window.__W*scale)").replace(f"({H0}*scale)", "(window.__H*scale)")
html = html.replace("<style>", f"<style>:root{{--W:{W0}px;--H:{H0}px}}", 1)

GROW = """function growSurface(){let mx=0,my=0;for(const k in model.positions){const p=model.positions[k];mx=Math.max(mx,p.x+(p.w||504));my=Math.max(my,p.y+(p.w||504)*760/840+120)}
const W=Math.max(window.__W0,Math.ceil(mx+2200)),H=Math.max(window.__H0,Math.ceil(my+2200));if(W===window.__W&&H===window.__H)return;window.__W=W;window.__H=H;
const r=document.documentElement.style;r.setProperty('--W',W+'px');r.setProperty('--H',H+'px');const s=document.getElementById('surface');s.style.width=(W*scale)+'px';s.style.height=(H*scale)+'px'}
window.__W0=window.__W=%d;window.__H0=window.__H=%d;
""" % (W0, H0)
ANCHOR = "let drag=null;document.addEventListener('pointerdown'"
assert html.count(ANCHOR) == 1, "no se encontró el punto de inserción"
html = html.replace(ANCHOR, GROW + ANCHOR)
assert html.rstrip().endswith("</body></html>")
html = html.rstrip()[: -len("</body></html>")] + "<script>growSurface();</script></body></html>"

# ---- 2) versión para artefacto ---------------------------------------------------------------
if artifact:
    head_old = re.match(r'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport"[^>]*><title>[^<]*</title>', html)
    assert head_old, "cabecera inesperada"
    html = f"<title>{os.environ.get('ARTIFACT_TITLE', 'Flujos de DocVault')}</title>" + html[head_old.end():]
    html = html.replace("</head><body>", "", 1).replace("</head>", "", 1)
    assert html.rstrip().endswith("</script></body></html>")
    html = html.rstrip()[: -len("</body></html>")]
    html += """
<style>
#hereNow,#save,#portable,#print,#reset,#markdown{display:none!important}
.fb-dialog{width:min(560px,calc(100vw - 32px));border:2px solid #181A1B;border-radius:16px;padding:22px;color:#181A1B;box-shadow:8px 8px 0 #181A1B}
.fb-dialog::backdrop{background:#181A1B60}.fb-dialog h2{font-size:18px;margin:0 0 8px}.fb-dialog p{font-size:13px;line-height:1.5;margin:0 0 10px;color:#5E646A}
.fb-dialog textarea{width:100%;height:240px;font:12px/1.4 ui-monospace,Menlo,monospace;border:1px solid #DCDCD9;border-radius:8px;padding:10px;resize:vertical}
.fb-dialog button{margin-top:12px;border:2px solid #181A1B;border-radius:8px;background:#FFE600;padding:8px 14px;font-size:13px;font-weight:700;cursor:pointer}
</style>
<script>
(function(){
  const btn=document.getElementById('copyFeedback');
  btn.onclick=async()=>{
    const json=feedbackJSON();
    try{await navigator.clipboard.writeText(json);toast('Feedback JSON copiado. Pégalo en el chat con Claude.');return}catch{}
    let d=document.querySelector('.fb-dialog');
    if(!d){d=document.createElement('dialog');d.className='fb-dialog';
      d.innerHTML='<h2>Copia este feedback</h2><p>No se pudo copiar automáticamente. Selecciona todo el texto (Ctrl/Cmd + A), cópialo y pégalo en el chat.</p><textarea readonly aria-label="Feedback en JSON"></textarea><div><button type="button" data-close>Cerrar</button></div>';
      d.querySelector('[data-close]').onclick=()=>d.close();document.body.append(d)}
    const ta=d.querySelector('textarea');ta.value=json;d.showModal();ta.focus();ta.select();
  };
})();
</script>
"""

dst.write_text(html, encoding="utf-8")
print(f"{dst} {len(html)//1024} KB{' (artefacto)' if artifact else ''}")
