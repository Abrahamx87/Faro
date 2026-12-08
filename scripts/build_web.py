"""Construye una edición estática sin duplicar las reglas de Faro."""
from __future__ import annotations

import argparse
from importlib.metadata import distribution
import hashlib
import json
from pathlib import Path
from shutil import copy2
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = ('pyodide.mjs', 'pyodide.asm.js', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json', 'package.json')
SAMPLES = ('legitimo.pdf', 'verificacion.html', 'contenido_disfrazado.pdf', 'correo_sospechoso.eml')
SITE = 'https://abrahamx87.github.io/Faro/'
HEAD_TAGS = (
    '<link rel="manifest" href="./manifest.webmanifest">'
    '<meta name="theme-color" content="#0c776d">'
    '<link rel="apple-touch-icon" href="./icons/apple-touch-icon.png">'
    '<meta property="og:type" content="website">'
    '<meta property="og:locale" content="es_MX">'
    '<meta property="og:title" content="Faro · Claridad antes de abrir">'
    '<meta property="og:description" content="Analizador de señales de phishing en archivos que funciona dentro de tu navegador, sin enviar tus archivos a ningún servidor.">'
    f'<meta property="og:url" content="{SITE}">'
    f'<meta property="og:image" content="{SITE}icons/og.png">'
    '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
    '<meta name="twitter:card" content="summary_large_image">'
)


def write_service_worker(output: Path) -> None:
    """Lista todos los archivos publicados y fija una versión según su contenido."""
    files = sorted(p for p in output.rglob('*') if p.is_file() and p.name not in ('sw.js', '.nojekyll'))
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(output).as_posix().encode())
        digest.update(path.read_bytes())
    assets = ['./'] + [f'./{p.relative_to(output).as_posix()}' for p in files]
    template = (ROOT / 'browser' / 'sw.js').read_text(encoding='utf-8')
    worker = template.replace("'__FARO_VERSION__'", repr(digest.hexdigest()[:16])).replace('__FARO_ASSETS__', json.dumps(assets))
    if '__FARO_' in worker:
        raise SystemExit('No se pudo generar sw.js.')
    (output / 'sw.js').write_text(worker, encoding='utf-8')


def build(output: Path, runtime: Path) -> None:
    pdf = distribution('pypdf')
    if pdf.version != '6.10.0':
        raise SystemExit('Instala la versión de pypdf indicada en requirements.txt.')
    for folder in (output, output / 'runtime', output / 'samples'):
        folder.mkdir(parents=True, exist_ok=True)
    for name in RUNTIME_FILES:
        copy2(runtime / name, output / 'runtime' / name)
    for name in ('app.js', 'icon.svg', 'styles.css'):
        copy2(ROOT / 'faro' / 'web' / name, output / name)
    (output / 'fonts').mkdir(exist_ok=True)
    for font in ('inter-latin.woff2', 'OFL.txt'):
        copy2(ROOT / 'faro' / 'web' / 'fonts' / font, output / 'fonts' / font)
    for name in ('transport.js', 'worker.mjs', 'manifest.webmanifest'):
        copy2(ROOT / 'browser' / name, output / name)
    (output / 'icons').mkdir(exist_ok=True)
    for icon in (ROOT / 'browser' / 'icons').glob('*.png'):
        copy2(icon, output / 'icons' / icon.name)
    for name in SAMPLES:
        # Se sirven como bytes, sin renderizar el HTML de ejemplo.
        copy2(ROOT / 'faro' / 'samples' / name, output / 'samples' / f'{name}.bin')

    with ZipFile(output / 'faro-engine.zip', 'w', ZIP_DEFLATED) as bundle:
        bundle.write(ROOT / 'faro' / 'engine.py', 'faro_engine.py')
        for entry in pdf.files or ():
            if ('__pycache__' in entry.parts or entry.suffix == '.pyc'
                    or not (entry.parts[0] == 'pypdf' or '.dist-info' in entry.parts[0])):
                continue
            bundle.write(pdf.locate_file(entry), entry.as_posix())

    html = (ROOT / 'faro' / 'web' / 'index.html').read_text(encoding='utf-8')
    html = html.replace('href="/icon.svg"', 'href="./icon.svg"').replace('src="/icon.svg"', 'src="./icon.svg"')
    html = html.replace('href="/styles.css"', 'href="./styles.css"').replace('href="/fonts/', 'href="./fonts/')
    html = html.replace('<script src="/app.js" defer></script>', '<script src="./transport.js" defer></script><script src="./app.js" defer></script>')
    html = html.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">\n  <meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\' \'wasm-unsafe-eval\'; worker-src \'self\'; connect-src \'self\'; style-src \'self\'; img-src \'self\' data:; object-src \'none\'; base-uri \'none\'; form-action \'none\'; frame-src \'none\'">')
    html = html.replace('<link rel="stylesheet" href="./styles.css">', '<link rel="stylesheet" href="./styles.css">' + HEAD_TAGS)
    html = html.replace('El archivo se analiza en el equipo que ejecuta Faro.', 'El archivo se analiza dentro de tu navegador.')
    html = html.replace('El motor los recibe en memoria y no contacta los enlaces que contienen.', 'Se revisan dentro del navegador, sin enviarlos a un servidor ni abrir sus enlaces.')
    html = html.replace('El contenido no se ejecuta. Límite de análisis: 15 segundos.', 'El primer inicio carga el motor. Después, cada análisis tiene un límite de 15 segundos.')
    html = html.replace('Los límites de memoria y CPU se aplican en Linux/macOS. El aislamiento de proceso no constituye una sandbox de malware.', 'La edición web usa un proceso de trabajo del navegador que se detiene al superar el límite de tiempo. No constituye una sandbox de malware.')
    html = html.replace('Código abierto</span></footer>', '<a href="https://github.com/Abrahamx87/Faro" aria-label="Código abierto en GitHub">Código abierto ↗</a></span></footer>')
    (output / 'index.html').write_text(html, encoding='utf-8')
    (output / '.nojekyll').touch()
    copy2(ROOT / 'LICENSE', output / 'LICENSE.txt')
    (output / 'AVISOS.txt').write_text(
        'Faro: licencia MIT, código fuente https://github.com/Abrahamx87/Faro\n'
        'Pyodide 0.27.7: MPL-2.0, código fuente https://github.com/pyodide/pyodide/tree/0.27.7\n'
        'pypdf 6.10.0: BSD-3-Clause, licencia incluida en faro-engine.zip.\n'
        'Inter 4 (tipografía): SIL Open Font License 1.1, texto en fonts/OFL.txt.\n', encoding='utf-8')
    if HEAD_TAGS not in html:
        raise SystemExit('No se insertaron las etiquetas del encabezado.')
    write_service_worker(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    build(args.output, args.runtime)
