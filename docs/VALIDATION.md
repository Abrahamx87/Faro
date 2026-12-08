# Validación de Faro 1.0

## Evidencia disponible

**Pruebas automatizadas (37).** Usan `unittest` y archivos sintéticos creados en memoria o las tres muestras inofensivas incluidas. Verifican: PDF legible, formularios y destinos, discrepancia de extensión (incluidos fragmentos HTML y texto con extensión `.html`), reglas sin duplicación, host real con usuario en URL, binarios fuera de alcance, PDF dañado/cifrado/con acciones, relaciones externas de Office, macros como presencia, rechazo de entidades XML, expansión ZIP limitada, límite de enlaces, tamaños vacíos/excesivos, proceso independiente, API de carga real, demostraciones, cabeceras, origen, Host, rutas restringidas, PDF largos (164 páginas) y la sincronía del catálogo de reglas entre motor, web y `docs/REGLAS.md`. La CI las ejecuta en Linux y Windows con Python 3.10 y 3.12.

**Evaluación con muestras etiquetadas.** `python scripts/evaluate.py` mide el motor con un corpus sintético de 145 muestras inofensivas escritas por el equipo (destinos `.invalid`) y, opcionalmente, con archivos legítimos reales de una carpeta (`--real-dir`). Reglas fijadas antes de medir:

- Un archivo está "marcado" si Faro le asigna 20 puntos o más (revisión recomendada o precaución alta).
- Los pesos de las reglas no se ajustaron con estos resultados.
- El corpus incluye casos directos (que las reglas deben detectar o dejar pasar), phishing **evasivo** que las reglas actuales no cubren y archivos **legítimos que sí activan reglas** (login guardado, PDF con JavaScript, macros corporativas, plantillas remotas, avisos de seguridad, iframes de analítica).

### Resultados con el corpus sintético (145 muestras: 70 con indicadores, 75 legítimas)

| Conjunto | Muestras | VP | FN | FP | VN | Precisión | Sensibilidad | Falsos positivos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Corpus completo | 145 | 55 | 15 | 20 | 55 | 0.733 | 0.786 | 0.267 |
| Solo casos directos | 90 | 45 | 0 | 0 | 45 | 1.000 | 1.000 | 0.000 |

Lectura: los casos directos se clasifican sin error porque fueron escritos para ejercitar las reglas; esa cifra mide **cobertura de las reglas, no eficacia**. Los 15 falsos negativos son el phishing evasivo: envío de credenciales por JavaScript, texto con dominios parecidos y PDF sin indicadores técnicos (5 de cada uno de tres tipos; los formularios con acción relativa sí alcanzaron 20 puntos por la contraseña). Los 20 falsos positivos son legítimos con regla: login guardado de un sitio real, PDF con JavaScript, macros corporativas y plantillas remotas corporativas. Estos son límites del enfoque basado en reglas, no errores de la prueba.

### Archivos legítimos reales (solo falsos positivos)

Se analizaron 300 archivos reales y legítimos tomados de `/usr` de un entorno Linux (documentación, plantillas y especificaciones de paquetes instalados): 242 `.txt`, 40 `.pdf`, 17 `.html` y 1 `.pptx`. No se incluyen en el repositorio por sus licencias; la evaluación se reproduce con `--real-dir` sobre cualquier carpeta.

| Versión del motor | Marcados (≥ 20) | Tasa de falsos positivos |
| --- | --- | --- |
| Antes de la corrección (0.1.0) | 14 de 300 | 4.7 % |
| Tras reconocer fragmentos HTML | 10 de 300 | 3.3 % |
| Tras no tratar texto plano con extensión `.html` como discrepancia (1.0.0) | 2 de 300 | 0.7 % |

La evaluación encontró un error real: plantillas y fragmentos HTML se marcaban como "extensión disfrazada" (30 puntos). Se corrigió con pruebas de regresión. Los 2 casos restantes son archivos `.txt` (formato txtar de pruebas de Go) que contienen páginas HTML completas; se conservan marcados porque un texto que contiene HTML puede ser un intento de disfrazar el archivo.

## Qué no demuestra esta validación

- No incluye phishing real ni campañas actuales; las muestras sintéticas las escribió el mismo equipo que escribió las reglas, así que la sensibilidad sobre casos directos está inflada por diseño.
- Hay pocos documentos Office reales y ninguno malicioso; el resultado sobre Office no es representativo.
- No se probó la hipótesis de usabilidad: no se midió si los reportes ayudan a decidir mejor a personas sin conocimientos técnicos.
- Un resultado alto o bajo nunca certifica que un archivo sea malicioso o seguro. No debe anunciarse una "efectividad" a partir del porcentaje de pruebas que pasan.

## Otras comprobaciones

- Interfaz revisada en escritorio y en un celular real (Chrome): inicio, demostraciones con 0, 30 y 60 puntos y resultados en la edición web publicada.
- La impresión a PDF depende del diálogo del navegador; no se verificó en todos los dispositivos ni navegadores móviles distintos de Chrome.

## Trabajo futuro

1. Calibrar pesos con phishing real etiquetado, separando datos de ajuste y de evaluación.
2. Prueba de usabilidad con consentimiento: comparar decisiones de usuarios con y sin Faro, con muestras contrabalanceadas y sin pedir abrir contenido peligroso.
3. Más cobertura de Office (campos, fórmulas) y de phishing evasivo (acciones relativas, envío por JavaScript, dominios parecidos).
