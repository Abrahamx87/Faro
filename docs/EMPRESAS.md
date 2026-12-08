# Faro en organizaciones

Guía para equipos de TI, seguridad o soporte que quieran usar Faro en una empresa, escuela o dependencia. Faro es software libre ([licencia MIT](../LICENSE)): puedes usarlo, adaptarlo e instalarlo en tu propia red sin pedir permiso ni pagar licencias.

## 1. Qué es y qué no es

Faro revisa un archivo o un correo antes de abrirlo y explica, con evidencia, qué señales de phishing encontró. Sirve para:

- Que una persona sin conocimientos técnicos decida con más información si abre un adjunto.
- Que la mesa de ayuda revise rápido un correo reportado como sospechoso.
- Revisar en lote una carpeta de adjuntos y ordenar cuáles atender primero.

**No es** un antivirus, una sandbox, un filtro de correo ni un servicio de reputación. No ejecuta el archivo, no visita sus enlaces y no consulta internet. Un puntaje bajo **no** certifica que un archivo sea seguro. Úsalo como una capa más, junto con el filtro de correo y el antivirus de la organización.

## 2. Cómo leer el resultado

| Puntaje | Nivel | Acción sugerida |
| --- | --- | --- |
| 0–19 | Pocas señales | Confirma que esperabas el archivo y que conoces al remitente. |
| 20–49 | Revisión recomendada | Verifica con el remitente por otro canal (llamada, chat interno) antes de abrirlo. |
| 50–100 | Precaución alta | No abras enlaces ni escribas contraseñas. Reporta el correo al área de seguridad. |
| — | Riesgo no determinado | Faro no pudo revisar todo el contenido (cifrado, dañado o formato no compatible). Trátalo como desconocido. |

El puntaje es una suma de reglas, no una probabilidad: 60 puntos no significa "60 % de probabilidad". Cada señal del reporte explica por qué importa y cuáles son sus falsos positivos frecuentes ([catálogo de reglas](REGLAS.md)).

## 3. Formas de usarlo

### a) Edición web (sin instalar nada)

Abre https://abrahamx87.github.io/Faro/. El archivo se analiza dentro del navegador y no se envía a ningún servidor. Después de la primera visita, la página funciona sin conexión y se puede instalar como aplicación desde el menú del navegador (**Instalar aplicación** o **Agregar a la pantalla de inicio**).

Requiere un navegador actual con WebAssembly (Chrome, Edge, Firefox o Safari recientes). La primera carga descarga unos 14 MB.

### b) Alojarlo en la red de la organización

Si la política de la organización no permite sitios externos, publica la edición web en un servidor interno:

```bash
pip install -r requirements.txt   # pypdf 6.10.0
npm ci
npm run build:web                 # genera la carpeta dist/
```

Copia `dist/` a cualquier servidor web estático (IIS, Nginx, Apache o un bucket interno) con HTTPS. No necesita base de datos ni procesos en el servidor. Recomendaciones para el servidor:

- Servir con HTTPS (lo exige el modo sin conexión).
- Encabezados sugeridos: `Content-Security-Policy` igual a la que trae `index.html`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` y `Cache-Control: no-cache` para `index.html` y `sw.js`.
- Tipo MIME `application/wasm` para `runtime/pyodide.asm.wasm`.

### c) Línea de comandos (mesa de ayuda y automatizaciones)

Con Python 3.10 o posterior:

```bash
pip install .
faro analyze reportados/ -r --format tabla          # tabla ordenada por puntaje
faro analyze reportados/ -r --format csv > lote.csv  # para Excel u hojas de cálculo
faro analyze correo.eml --format jsonl               # una línea JSON por archivo
faro analyze adjunto.pdf --fail-on high              # código de salida 3 si es precaución alta
```

Códigos de salida: `0` sin incidencias, `2` error de lectura o de límites, `3` cuando `--fail-on` encuentra un archivo del nivel indicado. Cada archivo se analiza en un proceso separado con límite de 15 segundos. El CSV protege las celdas que empiezan con `=`, `+`, `-` o `@` para que una hoja de cálculo no las ejecute como fórmulas.

Ejemplo de uso en un buzón de reportes: un script guarda cada correo reportado como `.eml` en una carpeta y ejecuta `faro analyze carpeta --format jsonl --fail-on high`. Si el código es 3, el caso se prioriza para el equipo de seguridad.

## 4. Correos (`.eml`)

Para revisar un correo completo, guárdalo como `.eml`:

- **Gmail:** abre el correo → menú `⋮` → **Descargar el mensaje**.
- **Outlook en la web:** abre el correo → menú `⋯` → **Guardar como** (los nombres del menú pueden cambiar entre versiones).
- **Thunderbird:** **Archivo → Guardar como → Archivo**.
- **Outlook de escritorio:** arrastra el correo a una carpeta; si guarda `.msg`, usa Outlook en la web para descargarlo como `.eml` (Faro no lee `.msg`).

Faro revisa el nombre visible frente a la dirección real, el `Reply-To`, lo que el servidor de correo registró en `Authentication-Results` (SPF, DKIM y DMARC), los enlaces del cuerpo y hasta 10 adjuntos con el mismo motor. **Importante:** Faro no verifica SPF/DKIM/DMARC por internet; solo lee el encabezado. Ese encabezado es confiable cuando lo añadió el servidor de tu organización.

## 5. Privacidad y cumplimiento

- Faro no recaba datos personales ni tiene cuentas, cookies o analítica ([aviso completo](https://abrahamx87.github.io/Faro/#privacidad) en la sección **Privacidad y términos** de la aplicación).
- Los archivos se analizan en memoria, en el navegador o en el equipo que ejecuta la edición local. No se guardan ni se envían a terceros.
- El historial es opcional, local y guarda solo resúmenes. Puede desactivarse por completo si se borra el almacenamiento del sitio.
- Los reportes descargados contienen nombres, enlaces y evidencia del archivo: clasifícalos según la información que contengan.
- Interfaz revisada con axe-core según WCAG 2.1 AA (contraste, títulos, navegación con teclado).

## 6. Límites conocidos

- No detecta phishing que no active ninguna regla: dominios parecidos con autenticación correcta, PDF sin indicadores técnicos o scripts escritos con bibliotecas como jQuery ([evaluación](VALIDATION.md)).
- Archivos legítimos con macros, formularios de inicio de sesión, plantillas corporativas o listas de correo pueden obtener 25–55 puntos.
- No analiza Office antiguo (`.doc`, `.xls`), `.msg`, ZIP genéricos, imágenes ni ejecutables (solo su nombre).
- La edición local en Windows no aplica límites de memoria y CPU del sistema operativo; conserva el tiempo máximo y el proceso separado.
- Los pesos no se han calibrado con phishing real de campañas actuales.

## 7. Soporte, seguridad y actualizaciones

- Problemas y sugerencias: [incidencias del repositorio](https://github.com/Abrahamx87/Faro/issues).
- Vulnerabilidades: repórtalas en privado según [SECURITY.md](../SECURITY.md).
- Cambios de cada versión: [CHANGELOG.md](../CHANGELOG.md). Las versiones publicadas están en [Releases](https://github.com/Abrahamx87/Faro/releases).
- Faro es un proyecto académico de código abierto mantenido por estudiantes; no ofrece soporte con tiempos de respuesta garantizados.
