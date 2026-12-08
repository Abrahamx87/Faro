<div align="center">

<img src="faro/web/icon.svg" alt="Faro" width="72">

# Faro

**Claridad antes de abrir.**

Analizador local de señales de phishing en archivos y correos. Reportes explicables, interfaz en español, uso sin conexión y código abierto.

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-347a91?style=flat-square)
![Licencia MIT](https://img.shields.io/badge/Licencia-MIT-0e766e?style=flat-square)
![Versión 1.1.0](https://img.shields.io/badge/Versi%C3%B3n-1.1.0-0e766e?style=flat-square)

</div>

## Probar en la web

**[Abrir Faro en el navegador](https://abrahamx87.github.io/Faro/)**

La edición web funciona en un navegador compatible con WebAssembly. No requiere instalar Python. Usa el mismo analizador que la edición local y procesa cada archivo dentro del navegador, sin enviarlo a un servidor. La primera carga descarga el motor y sus dependencias desde el sitio; los análisis posteriores no necesitan enviar los archivos a ninguna parte.

Para desarrollar esa edición, instala las dependencias Python de `requirements.txt` y usa `npm ci` seguido de `npm run build:web`. Sirve `dist/` por HTTP, por ejemplo con `python -m http.server 8765 --directory dist`. GitHub Actions construye y publica `dist/` en GitHub Pages. [AGENTS.md](AGENTS.md) documenta las reglas de trabajo para colaboradores y asistentes de código.

## Lo que ya funciona

- Carga por selección o arrastre de uno o varios archivos (hasta 20 por lote, 10 MiB cada uno), con tabla resumen y exportación CSV/JSON del lote.
- Identificación inicial del formato por contenido y estructura.
- Analizadores de PDF, HTML, TXT, correos `.eml` (remitente, respuesta, SPF/DKIM/DMARC registrados, cuerpo y adjuntos) y Office Open XML (DOCX/XLSX/PPTX y variantes con macros).
- Reglas con puntaje, explicación y evidencia. Cada regla suma una sola vez.
- Huella SHA-256, enlaces desactivados y reporte descargable en JSON.
- Reporte imprimible mediante el diálogo del navegador: **Imprimir / PDF → Guardar como PDF**.
- Historial opcional de resúmenes, guardado exclusivamente en el navegador.
- Cuatro demostraciones inofensivas procesadas por el mismo motor real, incluido un correo de suplantación.
- Interfaz adaptable, navegación con teclado y compatibilidad con movimiento reducido. Contraste y estructura de títulos revisados con axe-core según WCAG 2.1 AA.
- La edición web se puede instalar como aplicación y funciona sin conexión después de la primera visita: guarda la aplicación y el motor, nunca los archivos analizados.
- Página de **Privacidad y términos** dentro de la aplicación.
- Análisis en un proceso separado con tiempo y concurrencia limitados.

**Faro detecta indicadores; no certifica que un archivo sea seguro.** La puntuación no es una probabilidad. Un resultado parcial o no compatible aparece de forma explícita. Los pesos son heurísticos y no se han calibrado con phishing real; la [evaluación con muestras etiquetadas](docs/VALIDATION.md) documenta qué detecta y qué no.

## Inicio rápido

Requisitos: **Python 3.10 o posterior** y un navegador moderno. Node.js no es necesario para utilizar Faro. La primera instalación requiere internet para obtener pypdf; después, la aplicación puede funcionar sin conexión.

Descarga este repositorio como ZIP y descomprímelo, o clónalo. Abre una terminal dentro de la carpeta que contiene `pyproject.toml`.

### Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -e .
.venv\Scripts\python -m faro serve
```

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m faro serve
```

Abre **http://127.0.0.1:8765**. Para detener la aplicación, pulsa `Ctrl+C` en la terminal. El servidor escucha únicamente en la interfaz local por defecto. Si el puerto está ocupado, añade `--port 8766`.

Esta es la edición de escritorio local con interfaz web. La edición de GitHub Pages ejecuta el motor Python en el navegador; el servidor local sigue disponible para desarrollo y demostraciones, y no está diseñado para exposición pública.

## Demostración en tres minutos

1. Pulsa **Documento de clase**: observa el formato PDF y la ausencia de las señales evaluadas.
2. Pulsa **Nuevo análisis → Verificación de cuenta**: muestra el formulario de contraseña, el destino de red y el lenguaje de presión. El ejemplo obtiene **60 puntos**, sin que ello represente una probabilidad del 60 %.
3. En **Enlaces**, explica por qué la dirección aparece desactivada. El destino de demostración usa `.invalid`.
4. Revisa **Detalles técnicos** y descarga el reporte JSON.
5. Analiza **Un archivo disfrazado**: el nombre termina en `.pdf`, pero el motor identifica HTML.
6. Si deseas, activa **Guardar un resumen** y abre **Historial**.

Consulta [la guía para exponer](docs/DEMO.md), [la arquitectura](docs/ARCHITECTURE.md) y el [catálogo de reglas](docs/REGLAS.md).

## Línea de comandos

Con el entorno virtual activo:

```bash
python -m faro analyze documento.pdf
python -m faro analyze documento.pdf > reporte.json
```

Varios archivos o carpetas, con formatos para hojas de cálculo y automatizaciones:

```bash
python -m faro analyze adjuntos/ -r --format tabla
python -m faro analyze adjuntos/ -r --format csv > reporte.csv
python -m faro analyze correo.eml --fail-on high   # código 3 si algún archivo llega a precaución alta
```

Sin activar el entorno, sustituye `python` por `.venv/bin/python` en Linux/macOS o `.venv\Scripts\python` en Windows. Con un solo archivo la salida es el reporte JSON completo. Códigos de salida: 0 sin incidencias, 2 errores de entrada o de recursos, 3 cuando `--fail-on` encuentra un archivo del nivel indicado. Guía para organizaciones: [docs/EMPRESAS.md](docs/EMPRESAS.md).

## Alcance y límites

| Formato | Análisis disponible | Limitaciones principales |
| --- | --- | --- |
| PDF | Objetos, acciones, enlaces URI y texto | Texto de hasta 500 páginas dentro de un presupuesto de tiempo; sin OCR; no inspecciona adjuntos internos ni PDF cifrado |
| HTML | Formularios, contraseñas, enlaces, redirecciones y marcos ocultos | Revisión estática; no ejecuta JavaScript; HTML malformado u ofuscado puede evadir reglas |
| TXT y texto plano (`.txt`, `.md`, `.csv`, `.json`, `.log`…) | Enlaces y lenguaje de urgencia | Texto UTF-8, sin OCR |
| Correo (`.eml`) | Remitente y nombre visible, `Reply-To`, `Authentication-Results`, cuerpo HTML/texto y adjuntos | Hasta 10 adjuntos; no consulta SPF/DKIM/DMARC por internet, solo lee lo que registró el servidor; no analiza correos dentro de correos; Outlook `.msg` no es compatible |
| DOCX / XLSX / PPTX | XML, relaciones externas, presencia de macros y objetos embebidos | Sin descompilar macros ni inspeccionar objetos internos; no interpreta todos los campos, fórmulas o funciones de Office |
| ZIP genérico, Office antiguo, ejecutables, imágenes, LNK | Identificación inicial y nombre | Contenido no evaluado |

Límites: 10 MiB de entrada; contenedores Office de hasta 500 entradas y 20 MiB declarados de expansión; relación de compresión máxima 150:1; 200 enlaces; 12 000 objetos PDF; profundidad PDF 35; hasta dos análisis concurrentes y 15 segundos de tiempo de pared por proceso. Linux/macOS añaden límites de 512 MiB de memoria virtual y 12 segundos de CPU. En Windows esos límites de recursos del sistema operativo no se aplican; se conserva el tiempo máximo y el proceso separado.

No incluye antivirus, inteligencia de amenazas, reputación en línea, análisis dinámico ni detección completa de malware. Un archivo legítimo puede activar reglas. Un archivo malicioso puede no activarlas. **Los límites y el proceso separado no constituyen una sandbox de malware.**

## Privacidad

Los archivos se envían desde el navegador al proceso de Faro que tú ejecutas. En el uso local predeterminado, ese proceso está en tu propio equipo. El contenido se procesa en memoria, sin una carpeta de cargas, sin registros de contenido y sin envío a servicios externos. No se visitan los enlaces extraídos.

El historial está desactivado por defecto. Si lo activas, conserva nombre, tamaño, formato, huella, fecha, estado, puntaje y número de señales en `localStorage`; **no conserva el archivo, su contenido ni sus enlaces**. El nombre de un archivo puede contener información privada: usa el historial solo si deseas conservarlo. Los reportes JSON que descargues sí incluyen nombres, enlaces y evidencias; trátalos conforme a su contenido.

## Pruebas

```bash
python -m unittest discover -s tests -v
```

Las pruebas usan archivos sintéticos e inofensivos. Comprueban parsers, detección, duplicación de reglas, estados incompletos, contenedores acotados, cifrado, carga HTTP, cabeceras y restricciones de origen. **No equivalen a una medición de eficacia frente a campañas reales.**

## Evaluación

```bash
python scripts/evaluate.py                       # corpus sintético etiquetado (210 muestras)
python scripts/evaluate.py --real-dir RUTA       # añade archivos legítimos reales para medir falsos positivos
```

Con un umbral fijado de antemano (20 puntos), las 130 muestras directas del corpus se clasifican sin error; las muestras evasivas y los legítimos que activan reglas muestran los límites del enfoque (sensibilidad 0.818 y 25 % de falsos positivos en el corpus completo; 0.7 % de falsos positivos en 300 archivos legítimos reales). Detalles y salvedades en [VALIDATION.md](docs/VALIDATION.md).

## Estructura

```text
faro/
  engine.py          Identificación, extracción y reglas explicables
  service.py         Tiempo máximo y procesos de análisis
  worker.py          Límites del proceso y protocolo en memoria
  server.py          API local e interfaz web
  web/               HTML, CSS y JavaScript sin dependencias externas
  samples/           Cuatro archivos inofensivos de demostración
tests/               Pruebas del motor y la API
docs/                Arquitectura, validación, catálogo de reglas (REGLAS.md) y guía de exposición
```

## Equipo y contexto académico

Instituto Tecnológico de Morelia · Campus II · Ingeniería en Ciberseguridad · Desarrollo Sustentable.

- Abraham Alonso García Heredia
- Cristopher Razo Vega
- Hugo Yepez Serrano
- José Abraham Rodríguez Orozco
- Emiliano Nava Mier

El proyecto busca ampliar el acceso a la revisión de archivos y apoyar la educación digital. Su relación con los ODS 4, 8, 9 y 16 es una contribución propuesta, no un impacto cuantitativo ya demostrado.

## Contribuir

Revisa [CONTRIBUTING.md](CONTRIBUTING.md). Para reportar problemas de seguridad, consulta [SECURITY.md](SECURITY.md). Software publicado bajo [licencia MIT](LICENSE).
