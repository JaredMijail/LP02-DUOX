"""
generar_pdf.py - Convierte los entregables del proyecto final (Markdown) a PDF.

Arma una página HTML por documento (portada con los datos del grupo + el
Markdown convertido con `marked` + diagramas con `mermaid`) y la imprime a
PDF con Microsoft Edge o Google Chrome en modo headless.

Uso, desde la raíz del repositorio:
    python3 docs/proyecto_final/generar_pdf.py            # los 6 documentos
    python3 docs/proyecto_final/generar_pdf.py 03 06      # solo algunos

Salida: entregables/proyecto_final/PF_0N_<nombre>.pdf

`marked` y `mermaid` se cargan desde un CDN solo para dibujar el documento;
no forman parte de la solución del proyecto.
"""
from __future__ import annotations

import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
SALIDA = RAIZ / "entregables" / "proyecto_final"

DOCUMENTOS = [
    ("01_marco_teorico", "A", "Marco Teórico",
     "Gestión de memoria dinámica, asignadores y su relación con los compiladores",
     "Fundamentos de la organización de la memoria, la gestión manual frente a la "
     "automática, la interfaz malloc/free, las técnicas de asignación (listas libres, "
     "primer ajuste, etiquetas de frontera, división y coalescencia), la fragmentación "
     "y los errores clásicos de la memoria manual."),
    ("02_descripcion_justificacion", "B", "Descripción y Justificación del Problema",
     "Memoria dinámica manual para DUOXC sobre la máquina DUOS",
     "Planteamiento del problema, situación de partida (versión 1.1), requerimientos "
     "funcionales y no funcionales, alcance y justificación de cada decisión de diseño."),
    ("03_diseno_uml", "C", "Diseño de la Aplicación (UML)",
     "Casos de uso, componentes, clases, mapa de memoria, secuencias, actividades y estados",
     "Diseño del gestor del montículo y de su integración con el compilador YACC, el "
     "ensamblador y el visor de la máquina DUOS."),
    ("04_codigo_fuente", "D", "Código Fuente",
     "Índice del código, herramientas empleadas y fragmentos centrales",
     "Ubicación del código completo, archivos modificados en la versión 1.2 y "
     "fragmentos del asignador, del analizador semántico y del generador de código."),
    ("05_manual_usuario_tecnico", "E", "Manual de Usuario y Manual Técnico",
     "Uso de malloc/free en DUOXC, ejecución, visor, ABI de memoria.lib y mantenimiento",
     "Guía para escribir, compilar, ejecutar y depurar programas con memoria dinámica, "
     "y referencia técnica de la arquitectura, la convención de llamada, los algoritmos, "
     "las pruebas y la extensión del sistema."),
    ("06_experimentacion_resultados", "F", "Experimentación y Análisis de Resultados",
     "Tres escenarios de integración, cuatro escenarios del asignador y un experimento de rendimiento",
     "Metodología, resultados esperados y obtenidos, fotos del montículo, medición de la "
     "fragmentación y del costo de malloc/free, hallazgos y conclusiones."),
]

EQUIPO = [
    "Gonzalo Rodriguez Bohorquez",
    "Jared Mijail Ramirez Escalante",
    "David Felipe Lancheros Ramirez",
    "Jorge Andres Hernandez Garcia",
    "Sara Isabel Ospina Valderrama",
    "Juan Manuel Cristancho Alvarez",
    "Sebastian Steeven Rodriguez Ortiz",
]

CSS = r"""
@page { size: Letter; margin: 18mm 16mm 20mm 16mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, Helvetica, sans-serif; font-size: 10.5pt;
       color: #1d2733; line-height: 1.45; margin: 0; }
.banda { background: #1b3553; color: #fff; padding: 14px 22px; margin-bottom: 40px; }
.banda b { display: block; font-size: 11pt; letter-spacing: .3px; }
.banda span { font-size: 10pt; opacity: .9; }
.portada { page-break-after: always; }
.etiqueta { color: #2c5d8f; font-weight: 700; font-size: 10pt; letter-spacing: .5px;
            margin: 40px 0 10px; }
.portada h1 { font-size: 27pt; color: #1b3553; margin: 0 0 10px; line-height: 1.15;
              border: 0; }
.subtitulo { font-size: 14pt; color: #2c5d8f; margin: 0 0 22px; }
.raya { width: 170px; height: 5px; background: #2c5d8f; margin: 18px 0 26px; }
.descripcion { text-align: justify; margin-bottom: 40px; }
table.datos { width: 100%; border-collapse: collapse; font-size: 9.5pt; }
table.datos td { border: 1px solid #d5dde6; padding: 8px 12px; vertical-align: top; }
table.datos td:first-child { width: 26%; font-weight: 700; background: #f2f5f9; }
h1 { font-size: 17pt; color: #1b3553; border-bottom: 2px solid #2c5d8f; padding-bottom: 4px;
     margin-top: 0; }
h2 { font-size: 13.5pt; color: #1b3553; margin-top: 22px; page-break-after: avoid; }
h3 { font-size: 11.5pt; color: #2c5d8f; margin-top: 16px; page-break-after: avoid; }
p, li { text-align: justify; }
code { font-family: Consolas, "Courier New", monospace; font-size: 8.8pt; color: #23466b;
       background: #f2f5f9; padding: 0 3px; border-radius: 2px; }
pre { background: #f6f8fa; border: 1px solid #d5dde6; padding: 8px 10px; font-size: 8.3pt;
      line-height: 1.3; white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; color: #1d2733; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 14px; font-size: 8.8pt;
        page-break-inside: auto; }
th { background: #1b3553; color: #fff; text-align: left; padding: 5px 7px; }
td { border: 1px solid #d5dde6; padding: 4px 7px; vertical-align: top; }
tr:nth-child(even) td { background: #f6f8fa; }
tr { page-break-inside: avoid; }
blockquote { border-left: 4px solid #2c5d8f; background: #f2f5f9; margin: 10px 0;
             padding: 6px 12px; }
img { max-width: 100%; max-height: 120mm; display: block; margin: 8px auto 2px;
      border: 1px solid #ccd5df; }
img + em, p > em:only-child { display: block; text-align: center; }
.mermaid { text-align: center; margin: 10px 0 14px; page-break-inside: avoid; }
.mermaid svg { max-width: 100%; height: auto; max-height: 170mm; }
hr { border: 0; border-top: 1px solid #ccd5df; margin: 18px 0; }
"""


def pagina(md: str, letra: str, titulo: str, subtitulo: str, descripcion: str) -> str:
    css_titulo = titulo.replace('"', "")
    equipo = "<br>".join("• " + html.escape(n) for n in EQUIPO)
    portada = f"""
<div class="portada">
  <div class="banda"><b>UNIVERSIDAD NACIONAL DE COLOMBIA · FACULTAD DE INGENIERÍA</b>
  <span>Departamento de Ingeniería de Sistemas y Computación · Lenguajes de Programación (LP02)</span></div>
  <div class="etiqueta">PROYECTO FINAL · ENTREGABLE {letra}</div>
  <h1>{html.escape(titulo)}</h1>
  <div class="subtitulo">{html.escape(subtitulo)}</div>
  <div class="raya"></div>
  <p class="descripcion">{html.escape(descripcion)}</p>
  <table class="datos">
    <tr><td>Proyecto</td><td>Gestión manual de memoria dinámica (malloc/free) para el lenguaje DUOXC en la máquina DUOS</td></tr>
    <tr><td>Equipo de trabajo</td><td><b>Grupo F — Proyecto LP02-DUOX</b><br>{equipo}</td></tr>
    <tr><td>Docente</td><td>Prof. Jorge Eduardo Ortiz Triviño</td></tr>
    <tr><td>Arquitectura</td><td>Máquina de pila DUOX / DUOS (64 bits, 64 KiB de RAM, FPU IEEE 754 por software, dos núcleos)</td></tr>
    <tr><td>Compilador</td><td>DUOXC v1.2 en C99 + FLEX + YACC/Bison, integrado con el SPL en Python</td></tr>
    <tr><td>Repositorio</td><td>https://github.com/JaredMijail/LP02-DUOX (rama main)</td></tr>
    <tr><td>Periodo / Lugar</td><td>2026-II · Bogotá D.C., Colombia</td></tr>
  </table>
</div>"""
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<base href="{AQUI.as_uri()}/">
<title>{html.escape(titulo)}</title>
<style>{CSS}
@page {{
  @bottom-left {{ content: "Proyecto final · Entregable {letra}: {css_titulo}"; font-size: 8pt; color: #555;
                  font-family: "Segoe UI", Arial, sans-serif; border-top: 1px solid #ccd5df; }}
  @bottom-right {{ content: "Grupo F · LP02 · UNAL 2026-II · Página " counter(page) " de " counter(pages);
                   font-size: 8pt; color: #555; font-family: "Segoe UI", Arial, sans-serif;
                   border-top: 1px solid #ccd5df; }}
}}
@page :first {{ @bottom-left {{ content: none; border: 0; }} @bottom-right {{ content: none; border: 0; }} }}
</style>
<script src="https://cdn.jsdelivr.net/npm/marked@12/marked.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
</head><body>
{portada}
<div id="contenido"></div>
<script>
const md = {json.dumps(md)};
document.getElementById("contenido").innerHTML = marked.parse(md);
document.querySelectorAll("pre > code.language-mermaid").forEach(c => {{
  const d = document.createElement("div");
  d.className = "mermaid";
  d.textContent = c.textContent;
  c.parentElement.replaceWith(d);
}});
mermaid.initialize({{ startOnLoad: false, theme: "neutral", securityLevel: "loose",
                      themeVariables: {{ xyChart: {{ plotColorPalette: "#c0392b, #2c7bb6, #2e8b57" }} }},
                      flowchart: {{ useMaxWidth: true, htmlLabels: true }},
                      fontFamily: "Segoe UI, Arial, sans-serif" }});
mermaid.run({{ querySelector: ".mermaid" }}).then(() => {{
  document.title = "LISTO";
}}).catch(e => {{
  document.body.insertAdjacentHTML("afterbegin", "<pre>ERROR MERMAID: " + e + "</pre>");
}});
</script>
</body></html>"""


def navegador() -> str | None:
    candidatos = [
        shutil.which("msedge"), shutil.which("chrome"), shutil.which("google-chrome"),
        shutil.which("chromium"), shutil.which("chromium-browser"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    return next((c for c in candidatos if c and os.path.exists(c)), None)


def main(argv: list[str]) -> int:
    nav = navegador()
    if not nav:
        print("No se encontró Edge ni Chrome para imprimir a PDF.")
        return 1
    SALIDA.mkdir(parents=True, exist_ok=True)
    elegidos = [d for d in DOCUMENTOS if not argv or any(d[0].startswith(a) for a in argv)]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for nombre, letra, titulo, subtitulo, descripcion in elegidos:
            md = (AQUI / f"{nombre}.md").read_text(encoding="utf-8")
            hpath = Path(tmp) / f"{nombre}.html"
            hpath.write_text(pagina(md, letra, titulo, subtitulo, descripcion), encoding="utf-8")
            pdf = SALIDA / f"PF_{nombre}.pdf"
            if pdf.exists():
                pdf.unlink()
            r = subprocess.run(
                [nav, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                 "--allow-file-access-from-files", "--virtual-time-budget=30000",
                 "--run-all-compositor-stages-before-draw",
                 f"--user-data-dir={Path(tmp) / ('perfil_' + nombre)}",
                 f"--print-to-pdf={pdf}", hpath.as_uri()],
                capture_output=True, text=True, timeout=180)
            # Edge puede devolver el control antes de terminar de escribir el PDF
            tam_anterior = -1
            for _ in range(120):
                tam = pdf.stat().st_size if pdf.exists() else -1
                if tam > 10_000 and tam == tam_anterior:
                    break
                tam_anterior = tam
                time.sleep(0.5)
            ok = pdf.exists() and pdf.stat().st_size > 10_000
            print(f"  {'ok   ' if ok else 'FALLO'} {pdf.relative_to(RAIZ)}"
                  + (f" ({pdf.stat().st_size // 1024} KiB)" if pdf.exists() else "")
                  + ("" if ok else f"\n{r.stderr[-800:]}"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
