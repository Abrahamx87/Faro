import argparse
import csv
import json
import sys
from pathlib import Path

RISK_ORDER = {"low": 0, "unknown": 0, "medium": 1, "high": 2}
RISK_LABELS = {"low": "Pocas señales", "medium": "Revisión recomendada", "high": "Precaución alta", "unknown": "Riesgo no determinado"}
EXIT_ERROR, EXIT_FLAGGED = 2, 3


def collect(paths, recursive):
    """Expande carpetas en archivos, en orden estable y sin seguir enlaces simbólicos."""
    for path in paths:
        if path.is_dir():
            pattern = "**/*" if recursive else "*"
            yield from sorted(p for p in path.glob(pattern) if p.is_file() and not p.is_symlink())
        else:
            yield path


def analyze_path(path):
    from .engine import MAX_BYTES
    from .service import isolated_analysis
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    return isolated_analysis(data, path.name)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="faro", description="Faro · analizador estático local de archivos")
    commands = parser.add_subparsers(dest="command")
    web = commands.add_parser("serve", help="Abrir la interfaz local")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", default=8765, type=int)
    scan = commands.add_parser("analyze", help="Analizar uno o varios archivos o carpetas",
                               description="Con un solo archivo y sin --format, imprime el reporte JSON completo.")
    scan.add_argument("paths", nargs="+", type=Path, metavar="ARCHIVO_O_CARPETA")
    scan.add_argument("-r", "--recursive", action="store_true", help="Incluir subcarpetas")
    scan.add_argument("--format", choices=("json", "jsonl", "csv", "tabla"), help="Formato de salida (por omisión: json)")
    scan.add_argument("--fail-on", choices=("medium", "high"),
                      help="Terminar con código 3 si algún archivo alcanza este nivel (útil en automatizaciones)")
    args = parser.parse_args(argv)
    if args.command != "analyze":
        from .server import serve
        serve(getattr(args, "host", "127.0.0.1"), getattr(args, "port", 8765))
        return 0

    files = list(collect(args.paths, args.recursive))
    if not files:
        parser.exit(EXIT_ERROR, "Faro: no se encontraron archivos.\n")
    single = len(files) == 1 and not args.paths[0].is_dir()
    results, errors = [], 0
    for path in files:
        try:
            results.append((path, analyze_path(path), None))
        except (OSError, ValueError, RuntimeError) as exc:
            errors += 1
            results.append((path, None, str(exc)))

    if single and args.format in (None, "json"):
        path, report, error = results[0]
        if error:
            parser.exit(EXIT_ERROR, f"Faro: {error}\n")
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        emit(results, args.format or "json")

    threshold = RISK_ORDER[args.fail_on] if args.fail_on else None
    if threshold is not None and any(r and RISK_ORDER[r["risk"]] >= threshold for _, r, _ in results):
        return EXIT_FLAGGED
    return EXIT_ERROR if errors else 0


def row(path, report, error):
    if error:
        return {"archivo": str(path), "formato": "", "estado": "error", "puntaje": "", "nivel": "",
                "senales": "", "sha256": "", "error": error}
    return {"archivo": str(path), "formato": report["file"]["type"], "estado": report["status"],
            "puntaje": report["score"], "nivel": report["risk"], "senales": " ".join(s["id"] for s in report["signals"]),
            "sha256": report["file"]["sha256"], "error": ""}


def emit(results, fmt):
    out = sys.stdout
    if fmt == "json":
        print(json.dumps([report if report else {"file": {"name": str(path)}, "error": error}
                          for path, report, error in results], ensure_ascii=False, indent=2))
    elif fmt == "jsonl":
        for path, report, error in results:
            print(json.dumps(report if report else {"file": {"name": str(path)}, "error": error}, ensure_ascii=False))
    elif fmt == "csv":
        writer = csv.DictWriter(out, fieldnames=list(row(Path(""), None, "x")), lineterminator="\n")
        writer.writeheader()
        for item in results:
            values = row(*item)
            writer.writerow({k: (f"'{v}" if isinstance(v, str) and v and v[0] in "=+-@" else v) for k, v in values.items()})
    else:
        width = max(len(str(p)) for p, _, _ in results)
        width = min(max(width, 7), 60)
        print(f"{'ARCHIVO':<{width}}  PUNTAJE  NIVEL")
        for path, report, error in sorted(results, key=lambda r: -(r[1]["score"] if r[1] else -1)):
            name = str(path)
            name = name if len(name) <= width else "…" + name[-(width - 1):]
            if error:
                print(f"{name:<{width}}  {'—':>7}  Error: {error}")
            else:
                print(f"{name:<{width}}  {report['score']:>7}  {RISK_LABELS[report['risk']]}")


if __name__ == "__main__":
    sys.exit(main())
