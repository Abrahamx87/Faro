"""Detección heurística. Nunca abre enlaces ni ejecuta contenido analizado."""
from __future__ import annotations

import hashlib
import io
import ipaddress
import re
import time
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import PurePath
from urllib.parse import urlsplit
from xml.etree import ElementTree

MAX_BYTES = 10 * 1024 * 1024
MAX_EXPANDED = 20 * 1024 * 1024
MAX_MEMBERS = 500
MAX_URLS = 200
MAX_PAGES = 500
PDF_TEXT_SECONDS = 7  # presupuesto de tiempo para leer texto; deja margen al límite de 15 s del proceso
VERSION = "1.1.0"
URL_RE = re.compile(r"https?://[^\s<>\"'\x00-\x20]+", re.I)
TEXT_EXTENSIONS = {"", ".txt", ".text", ".md", ".csv", ".tsv", ".json", ".log", ".xml", ".ini", ".yaml", ".yml", ".eml"}
EXTENSIONS = {"pdf": {".pdf"}, "html": {".html", ".htm", ".xhtml"}, "text": TEXT_EXTENSIONS,
              "docx": {".docx", ".docm"}, "xlsx": {".xlsx", ".xlsm"}, "pptx": {".pptx", ".pptm"},
              "eml": TEXT_EXTENSIONS}
LABELS = {"pdf": "Documento PDF", "html": "Documento HTML", "text": "Texto UTF-8",
          "docx": "Documento de Word", "xlsx": "Libro de Excel", "pptx": "Presentación PowerPoint",
          "eml": "Correo electrónico", "zip": "Archivo ZIP", "unknown": "Formato no compatible"}
MAX_ATTACHMENTS = 10
EMAIL_HEADERS = {"from", "to", "cc", "subject", "date", "received", "return-path", "message-id", "mime-version",
                 "delivered-to", "reply-to", "content-type", "x-mailer", "authentication-results", "dkim-signature"}
RISKY_ATTACHMENT = re.compile(r"\.(?:exe|scr|com|pif|bat|cmd|ps1|vbs|vbe|js|jse|wsf|hta|lnk|msi|jar|iso|img|vhd|cpl|reg)$", re.I)


class LimitReached(ValueError):
    pass


class Findings:
    def __init__(self):
        self.signals = {}
        self.links = []
        self._seen_links = set()
        self.warnings = []

    def add(self, ident, title, severity, weight, explanation, evidence):
        if ident not in self.signals:
            self.signals[ident] = {"id": ident, "title": title, "severity": severity,
                                   "weight": weight, "explanation": explanation, "evidence": []}
        evidence = str(evidence)[:300]
        if evidence not in self.signals[ident]["evidence"] and len(self.signals[ident]["evidence"]) < 6:
            self.signals[ident]["evidence"].append(evidence)

    def warn(self, message):
        if message not in self.warnings:
            self.warnings.append(message)

    def link(self, raw, source):
        raw = str(raw).strip()[:2048]
        if not raw.lower().startswith(("http://", "https://")) or raw in self._seen_links:
            return
        if len(self.links) >= MAX_URLS:
            self.warn("Se alcanzó el límite de 200 enlaces; el análisis es parcial.")
            return
        self._seen_links.add(raw)
        try:
            parts = urlsplit(raw)
            host = parts.hostname or ""
            port = parts.port
            host.encode("idna")
        except (ValueError, UnicodeError):
            self.warn("Se encontró un enlace con sintaxis no interpretable.")
            return
        flags = []
        if parts.scheme.lower() == "http":
            flags.append("Sin HTTPS")
            self.add("url.http", "Enlace sin cifrado HTTPS", "low", 5,
                     "HTTP no cifra el transporte. Esta señal por sí sola no demuestra phishing.", raw)
        try:
            ipaddress.ip_address(host)
            flags.append("Dirección IP")
            self.add("url.ip", "Dirección IP como destino", "medium", 15,
                     "Una IP puede ocultar la identidad del servicio; también aparece en usos legítimos.", raw)
        except ValueError:
            pass
        if parts.username is not None:
            flags.append("Usuario en URL")
            self.add("url.userinfo", "Identidad engañosa en el enlace", "high", 25,
                     "El texto anterior a @ no es el dominio de destino. Revisa el host real del enlace.", raw)
        if any(p.startswith("xn--") for p in host.lower().split(".")):
            flags.append("Dominio internacionalizado")
            self.add("url.idn", "Dominio internacionalizado", "low", 5,
                     "Puede ser legítimo; conviene revisar si sus caracteres imitan a otra marca.", raw)
        if port and port not in (80, 443):
            flags.append("Puerto inusual")
            self.add("url.port", "Enlace con puerto poco habitual", "low", 5,
                     "El puerto requiere una revisión contextual; no confirma una amenaza.", raw)
        self.links.append({"url": raw, "host": host, "source": source, "flags": flags})


class HTMLIndicators(HTMLParser):
    def __init__(self, findings):
        super().__init__(convert_charrefs=True)
        self.f = findings
        self.forms = []
        self.form = None
        self.passwords = 0
        self.text = []
        self.skip = 0
        self.anchor = None
        self.in_script = False
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "script":
            self.in_script = True
        if tag == "form":
            self.form = {"action": a.get("action", ""), "password": False}
            self.forms.append(self.form)
        if tag == "input" and a.get("type", "").lower() == "password":
            self.passwords += 1
            if self.form is not None:
                self.form["password"] = True
        for attr in ("href", "src", "action"):
            if a.get(attr):
                self.f.link(a[attr], f"HTML: {tag}/{attr}")
        if tag == "a":
            self.anchor = [a.get("href", ""), ""]
        if tag == "iframe" and (a.get("width") == "0" or "display:none" in a.get("style", "").replace(" ", "").lower() or "hidden" in a):
            self.f.add("html.hidden_frame", "Marco de contenido oculto", "medium", 15,
                       "Un iframe oculto puede cargar contenido que el usuario no ve.", str(a))
        if tag == "meta" and a.get("http-equiv", "").lower() == "refresh":
            self.f.add("html.redirect", "Redirección automática", "medium", 10,
                       "El documento solicita cambiar de página automáticamente.", a.get("content", ""))

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        if tag == "script":
            self.in_script = False
        if tag == "form":
            self.form = None
        if tag == "a" and self.anchor:
            target, label = self.anchor
            try:
                shown = URL_RE.search(label)
                if shown and urlsplit(shown[0]).hostname != urlsplit(target).hostname:
                    self.f.add("html.link_mismatch", "El texto y el destino del enlace no coinciden", "high", 25,
                               "El enlace muestra una dirección, pero conduce a otro dominio.", f"Muestra {shown[0]} → destino {target}")
            except ValueError:
                pass
            self.anchor = None

    def handle_data(self, data):
        if self.in_script and sum(map(len, self.scripts)) < 200_000:
            self.scripts.append(data)
        if not self.skip:
            self.text.append(data)
            if self.anchor:
                self.anchor[1] += data


def _scan_text(text, f, source):
    for match in URL_RE.finditer(text):
        f.link(match[0].rstrip(".,;)}]"), source)
    terms = re.findall(r"\b(?:urgente|urgent|verifica tu cuenta|verify your account|cuenta suspendida|account suspended|en las próximas 24 horas)\b", text.lower())
    if terms:
        f.add("text.urgency", "Lenguaje de urgencia o presión", "low", 5,
              "La presión para actuar puede acompañar un engaño. También existe en mensajes legítimos.", ", ".join(sorted(set(terms))))


def _html(data, f):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("windows-1252", errors="replace")
        f.warn("El HTML no está codificado en UTF-8; se usó una interpretación alternativa.")
    parser = HTMLIndicators(f)
    parser.feed(text)
    parser.close()
    if parser.passwords:
        f.add("html.password", "Formulario que solicita una contraseña", "medium", 20,
              "Un archivo adjunto que pide credenciales merece revisión antes de utilizarse.", f"{parser.passwords} campo(s) de contraseña")
    for form in parser.forms:
        if form["password"] and form["action"].strip().startswith(("http://", "https://", "//")):
            f.add("html.credential_destination", "Contraseña enviada a un destino de red", "high", 35,
                  "El formulario del archivo puede enviar credenciales fuera del documento. Confirma su legitimidad por otro medio.", form["action"])
    script = "\n".join(parser.scripts)
    if (re.search(r"\b(?:fetch|XMLHttpRequest|sendBeacon|WebSocket)\b|\$\.(?:post|ajax)\(", script)
            and re.search(r"\.value\b|\bFormData\(|\.elements\b", script)):
        targets = [m[0].rstrip(".,;)}]'\"") for m in URL_RE.finditer(script)]
        if targets:
            for target in targets[:20]:
                f.link(target, "HTML: script")
            f.add("html.script_exfil", "Script que envía lo que escribes a un destino de red", "high", 30,
                  "Un script del archivo lee lo que se escribe en la página y lo envía a otro sitio, sin usar un formulario visible.", ", ".join(targets[:3]))
    _scan_text(" ".join(parser.text), f, "Texto visible HTML")
    return {"forms": len(parser.forms), "password_fields": parser.passwords, "scripts": len(parser.scripts)}


def _looks_like_email(data):
    head = data[:16384].decode("latin-1")
    block = re.split(r"\r?\n\r?\n", head, maxsplit=1)[0]
    names = [m.group(1).lower() for m in re.finditer(r"^([A-Za-z][A-Za-z0-9-]{1,40}):", block, re.M)]
    return bool(names) and re.match(r"[A-Za-z][A-Za-z0-9-]{1,40}:", head) is not None \
        and "from" in names and len(EMAIL_HEADERS.intersection(names)) >= 3


def _base_domain(domain):
    parts = [p for p in domain.lower().strip(".").split(".") if p]
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in ("com", "org", "net", "gob", "edu", "co", "ac", "gov"):
        return ".".join(parts[-3:])
    # Dominios reservados para documentación y pruebas (RFC 2606): example.com, *.example.invalid…
    if len(parts) >= 3 and (parts[-2] == "example" or parts[-1] in ("invalid", "test", "example")):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _email(data, f, depth):
    import email
    import email.header
    from email import policy
    from email.utils import getaddresses
    msg = email.message_from_bytes(data, policy=policy.compat32)

    def header(name):
        values = msg.get_all(name) or []
        out = []
        for value in values:
            try:
                out.append(str(email.header.make_header(email.header.decode_header(str(value)))))
            except Exception:
                out.append(str(value))
        return out

    sender = getaddresses(header("From"))
    name, address = sender[0] if sender else ("", "")
    domain = address.rsplit("@", 1)[-1].lower() if "@" in address else ""
    reply = [a for _, a in getaddresses(header("Reply-To")) if "@" in a]
    for other in reply:
        if domain and _base_domain(other.rsplit("@", 1)[-1]) != _base_domain(domain):
            f.add("email.reply_to_mismatch", "Las respuestas van a otro dominio", "medium", 15,
                  "Si respondes, el mensaje llegará a un dominio distinto al del remitente. Es común en fraudes que piden contestar con datos.",
                  f"De: {address} · Responder a: {other}")
    shown = re.findall(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)|\b((?:[\w-]+\.)+(?:com|net|org|mx|gob|edu|io|co|es))\b", name, re.I)
    for at_domain, plain in shown:
        claimed = (at_domain or plain).lower()
        if domain and _base_domain(claimed) != _base_domain(domain):
            f.add("email.display_name_spoof", "El nombre del remitente aparenta otra dirección", "high", 25,
                  "El nombre visible muestra un dominio diferente al de la dirección real que envió el correo.",
                  f"Nombre: {name} · Dirección real: {address}")
    failures = []
    for result in header("Authentication-Results"):
        failures += [f"{k.lower()}={v.lower()}" for k, v in re.findall(r"\b(spf|dkim|dmarc)\s*=\s*(fail|softfail|permerror)\b", result, re.I)]
    if failures:
        f.add("email.auth_fail", "El remitente no pasó la verificación", "high", 30,
              "El servidor que recibió el correo registró una falla de SPF, DKIM o DMARC. Si ese encabezado lo añadió el servidor de tu organización, indica una posible suplantación.",
              ", ".join(sorted(set(failures))))
    subject = (header("Subject") or [""])[0]
    _scan_text(subject, f, "Asunto del correo")

    attachments, parts, expanded = [], 0, 0
    for part in msg.walk():
        if part.is_multipart():
            continue
        parts += 1
        if parts > MAX_MEMBERS:
            f.warn("El correo tiene demasiadas partes; el análisis es parcial.")
            break
        ctype = part.get_content_type()
        filename = part.get_filename()
        disposition = (part.get("Content-Disposition") or "").split(";")[0].strip().lower()
        payload = part.get_payload(decode=True) or b""
        expanded += len(payload)
        if expanded > MAX_EXPANDED:
            raise LimitReached("El contenido decodificado del correo supera el límite de análisis.")
        if filename or disposition == "attachment":
            attachments.append((filename or "adjunto sin nombre", payload, ctype))
            continue
        charset = part.get_content_charset() or "utf-8"
        try:
            text = payload.decode(charset, errors="replace")
        except LookupError:
            text = payload.decode("utf-8", errors="replace")
        if ctype == "text/html":
            _html(text.encode("utf-8"), f)
        elif ctype.startswith("text/"):
            _scan_text(text, f, "Cuerpo del correo")

    summary = []
    for index, (filename, payload, ctype) in enumerate(attachments):
        if index >= MAX_ATTACHMENTS:
            f.warn(f"El correo tiene más de {MAX_ATTACHMENTS} adjuntos; los demás no se analizaron.")
            break
        if RISKY_ATTACHMENT.search(filename):
            f.add("email.dangerous_attachment", "Adjunto que puede ejecutar código", "high", 35,
                  "El tipo de este adjunto puede ejecutar programas o scripts al abrirse. Los correos legítimos rara vez lo envían.", filename)
        entry = {"name": filename[:180], "size": len(payload), "type": ctype}
        if depth == 0 and payload:
            sub = analyze(payload, filename, _depth=1)
            entry.update(score=sub["score"], status=sub["status"], kind=sub["file"]["type"])
            for signal in sub["signals"]:
                for evidence in signal["evidence"] or [""]:
                    f.add(signal["id"], signal["title"], signal["severity"], signal["weight"], signal["explanation"],
                          f"Adjunto {filename}: {evidence}")
            for link in sub["links"]:
                f.link(link["url"], f"Adjunto {filename}: {link['source']}")
            for warning in sub["warnings"]:
                f.warn(f"Adjunto {filename}: {warning}")
        elif payload:
            f.warn(f"El adjunto {filename} está dentro de otro correo y no se analizó.")
        summary.append(entry)
    return {"from": address[:200], "display_name": name[:200], "reply_to": ", ".join(reply)[:200],
            "subject": subject[:200], "date": (header("Date") or [""])[0][:80], "parts": parts,
            "authentication": ", ".join(sorted(set(failures))) or ("sin fallas registradas" if header("Authentication-Results") else "sin encabezado"),
            "attachments": summary}


def _pdf(data, f):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise LimitReached("La dependencia pypdf no está disponible en este entorno. Instala Faro con sus dependencias para analizar PDF.") from None
    reader = PdfReader(io.BytesIO(data), strict=False)
    if reader.is_encrypted:
        f.warn("PDF cifrado: no se inspeccionó su contenido. No se intentó obtener la contraseña.")
        return {"encrypted": True}
    root = reader.trailer["/Root"]
    visited = set()
    counter = [0]

    def walk(obj, depth=0):
        from pypdf.generic import DictionaryObject, ArrayObject, IndirectObject
        if depth > 35:
            f.warn("Se alcanzó el límite de profundidad de objetos PDF.")
            return
        if isinstance(obj, IndirectObject):
            key = (obj.idnum, obj.generation)
            if key in visited:
                return
            visited.add(key)
            obj = obj.get_object()
        counter[0] += 1
        if counter[0] > 12000:
            raise LimitReached("Demasiados objetos PDF para el límite de análisis.")
        if isinstance(obj, DictionaryObject):
            action = str(obj.get("/S", ""))
            if action == "/JavaScript" or "/JS" in obj:
                f.add("pdf.javascript", "JavaScript incorporado en el PDF", "medium", 20,
                      "El PDF contiene una acción de script. No se ejecutó y puede tener usos legítimos.", "Objeto PDF: /JavaScript o /JS")
            if action == "/Launch":
                f.add("pdf.launch", "Acción para abrir un recurso externo", "high", 45,
                      "El documento incluye una acción Launch, que requiere revisar el recurso que intenta abrir.", "Objeto PDF: /S /Launch")
            if "/OpenAction" in obj or "/AA" in obj:
                f.add("pdf.auto_action", "Acciones automáticas en el PDF", "low", 5,
                      "Se detectó una acción al abrir o interactuar. Puede ser navegación legítima.", "/OpenAction o /AA")
            if "/EmbeddedFiles" in obj or str(obj.get("/Type", "")) == "/EmbeddedFile":
                f.add("pdf.embedded", "Archivo adjunto dentro del PDF", "medium", 15,
                      "El PDF contiene archivos internos. Faro no analiza su contenido.", "/EmbeddedFiles o /EmbeddedFile")
                f.warn("No se inspeccionaron los archivos embebidos dentro del PDF.")
            if "/URI" in obj:
                f.link(str(obj["/URI"]), "Acción URI del PDF")
            for key, value in obj.items():
                if key not in ("/Parent", "/P"):
                    walk(value, depth + 1)
        elif isinstance(obj, ArrayObject):
            for value in obj:
                walk(value, depth + 1)

    walk(root)
    count = len(reader.pages)
    budget = 0
    scanned = 0
    deadline = time.perf_counter() + PDF_TEXT_SECONDS
    for page in reader.pages[:MAX_PAGES]:
        content = page.get_contents()
        if content and len(content.get_data()) > MAX_EXPANDED:
            raise LimitReached("Contenido PDF expandido superior al límite de análisis.")
        text = page.extract_text() or ""
        budget += len(text)
        if budget > MAX_EXPANDED:
            raise LimitReached("Texto PDF superior al límite de extracción.")
        _scan_text(text, f, "Texto del PDF")
        scanned += 1
        if time.perf_counter() > deadline:
            break
    if scanned < count:
        f.warn(f"Solo se inspeccionó el texto de las primeras {scanned} de {count} páginas (límite de {MAX_PAGES} páginas o de tiempo).")
    return {"pages": count, "encrypted": False, "objects_checked": counter[0]}


def _open_zip(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    members = z.infolist()
    if len(members) > MAX_MEMBERS:
        z.close()
        raise LimitReached("El contenedor supera el límite de 500 entradas.")
    if sum(m.file_size for m in members) > MAX_EXPANDED or any(m.file_size > MAX_EXPANDED or (m.compress_size and m.file_size / m.compress_size > 150) for m in members):
        z.close()
        raise LimitReached("El contenedor supera el límite de expansión o compresión.")
    if any(m.flag_bits & 1 for m in members):
        z.close()
        raise LimitReached("El contenedor está cifrado; no se inspeccionó su contenido.")
    return z


def _office(z, f):
    parts = 0
    for member in z.infolist():
        name = member.filename
        if name.lower().endswith("vbaproject.bin"):
            f.add("office.macros", "Proyecto de macros incorporado", "high", 30,
                  "El documento contiene macros. Se detectó su presencia; no se ejecutaron ni descompilaron.", name)
            f.warn("El código de las macros no fue inspeccionado.")
        if "/embeddings/" in name.lower():
            f.add("office.embedded", "Objeto embebido en el documento", "medium", 15,
                  "Hay un archivo interno que requiere revisión independiente.", name)
            f.warn("No se inspeccionó el contenido de los objetos embebidos de Office.")
        if not name.endswith((".xml", ".rels")):
            continue
        raw = z.read(member)
        if re.search(br"<!\s*(?:DOCTYPE|ENTITY)", raw, re.I):
            raise LimitReached("XML con declaraciones DTD o entidades: análisis detenido.")
        root = ElementTree.fromstring(raw)
        parts += 1
        texts = []
        for item in root.iter():
            if item.tag.endswith("}Relationship") and item.get("TargetMode", "").lower() == "external":
                target = item.get("Target", "")
                f.link(target, f"Relación externa: {name}")
                if "attachedtemplate" in item.get("Type", "").lower():
                    f.add("office.remote_template", "Plantilla externa de Office", "high", 30,
                          "El archivo solicita una plantilla externa. Este recurso no se descargó.", target)
            if item.text:
                texts.append(item.text)
        _scan_text(" ".join(texts), f, f"Texto Office: {name}")
    return {"xml_parts": parts, "container_entries": len(z.infolist())}


def analyze(data: bytes, filename: str, _depth: int = 0):
    started = time.perf_counter()
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Selecciona un archivo no vacío de hasta 10 MiB.")
    filename = str(filename).replace("\\", "/").rsplit("/", 1)[-1][:180] or "archivo"
    f = Findings()
    kind, status, details = "unknown", "complete", {}
    z = None
    # Regla basada solo en el nombre: se evalúa antes de leer el contenido para
    # que también aplique a binarios que el motor no puede interpretar.
    if re.search(r"\.(?:pdf|docx?|xlsx?|jpg|png)\.(?:exe|scr|com|lnk|hta|js|vbs)$", filename, re.I):
        f.add("file.double_extension", "Nombre con doble extensión engañosa", "high", 40,
              "La extensión final cambia el tipo aparente del archivo.", filename)
    try:
        if data.startswith(b"%PDF-"):
            kind = "pdf"
        elif data.startswith((b"PK\x03\x04", b"PK\x05\x06")):
            kind = "zip"
            z = _open_zip(data)
            names = set(z.namelist())
            if "[Content_Types].xml" in names:
                for prefix, candidate in (("word/", "docx"), ("xl/", "xlsx"), ("ppt/", "pptx")):
                    if any(n.startswith(prefix) for n in names):
                        kind = candidate
                        break
        elif _looks_like_email(data):
            kind = "eml"
        else:
            text = data.decode("utf-8-sig", errors="strict")
            if not text:
                kind = "text"
            elif "\x00" not in text and sum(c.isprintable() or c in "\r\n\t" for c in text) / len(text) > .90:
                head = text[:65536]
                is_html = re.search(r"<(?:!doctype\s+html|html\b|head\b|body\b|form\b)", head, re.I)
                if not is_html and PurePath(filename).suffix.lower() in (".html", ".htm"):
                    # Fragmentos y plantillas HTML sin etiqueta <html>: con extensión HTML y al menos dos etiquetas de contenido.
                    is_html = len(re.findall(r"<(?:div|p|h[1-6]|a|span|ul|ol|li|table|section|article|nav|script|img|style|link|meta|br|input|iframe)\b", head, re.I)) >= 2
                kind = "html" if is_html else "text"
        suffix = PurePath(filename).suffix.lower()
        # Un texto plano con extensión .html/.htm (plantillas, fragmentos) no oculta nada ni puede ejecutar scripts: no es una discrepancia.
        plain_named_html = kind == "text" and suffix in (".html", ".htm")
        if kind in EXTENSIONS and suffix not in EXTENSIONS[kind] and not plain_named_html:
            f.add("file.extension_mismatch", "La extensión no coincide con el contenido", "high", 30,
                  "El nombre sugiere un formato diferente al identificado. Puede ser un error o un intento de disfrazar el archivo.", f"Extensión: {suffix or '(sin extensión)'} · contenido: {LABELS[kind]}")
        if kind == "pdf":
            details = _pdf(data, f)
        elif kind == "html":
            details = _html(data, f)
        elif kind == "text":
            _scan_text(text, f, "Texto del archivo")
            details = {"characters": len(text)}
        elif kind in ("docx", "xlsx", "pptx"):
            details = _office(z, f)
        elif kind == "eml":
            details = _email(data, f, _depth)
        else:
            status = "unsupported"
            f.warn("Formato fuera del alcance: no se evaluó su contenido. Se admiten PDF, HTML, texto, correos (.eml) y Office Open XML; no ZIP genérico, Office antiguo, imágenes, ejecutables ni accesos directos.")
    except UnicodeDecodeError:
        status = "unsupported"
        f.warn("Formato binario o codificación fuera del alcance de Faro.")
    except Exception as exc:
        status = "partial"
        f.warn(str(exc)[:250] if isinstance(exc, LimitReached) else "No se pudo completar la lectura de la estructura. El archivo podría estar dañado o usar características no compatibles.")
    finally:
        if z:
            z.close()
    if f.warnings and status == "complete":
        status = "partial"
    score = min(100, sum(s["weight"] for s in f.signals.values()))
    risk = "high" if score >= 50 else "medium" if score >= 20 else "low"
    if status != "complete" and score < 20:
        risk = "unknown"
    return {"schema_version": 1, "engine_version": VERSION,
            "analyzed_at": datetime.now(timezone.utc).isoformat(),
            "file": {"name": filename, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "type": kind, "type_label": LABELS[kind]},
            "status": status, "score": score, "risk": risk,
            "signals": list(f.signals.values()), "links": f.links, "details": details,
            "warnings": f.warnings, "duration_ms": round((time.perf_counter() - started) * 1000),
            "limitations": ["La puntuación es una suma heurística; no es una probabilidad de phishing.",
                            "La ausencia de señales no garantiza que un archivo sea seguro.",
                            "No incluye antivirus, reputación de dominios, OCR ni análisis dinámico.",
                            "No abre enlaces, descarga recursos ni ejecuta macros o scripts."]}
