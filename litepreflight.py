"""Find likely browser portability issues without running notebook cells."""
import argparse
import ast
import io
import json
import tokenize
from pathlib import Path, PureWindowsPath

RULES = {
    "LP01": "Shell command. Replace it with Python or prepare the files before deployment.",
    "LP02": "Desktop path. Bundle the file and use a relative path in the notebook.",
    "LP03": "Process or desktop dependency. Test a browser-compatible alternative.",
    "LP04": "Shell pip install. Check wheel support and try %pip in a compatible kernel.",
    "LP05": "Cell magic skipped. Verify support in your target kernel.",
    "LP06": "Colab API. Replace hosted drive or upload helpers with bundled files.",
    "LP07": "Could not parse this cell. Check syntax and IPython extensions manually.",
}


def _string_lines(source):
    """Lines starting inside a multiline string, even in a mixed IPython cell."""
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.STRING:
                yield from range(token.start[0] + 1, token.end[0] + 1)
    except (tokenize.TokenError, IndentationError):
        # Let the parser below report any remaining syntax error.
        return


def scan(source):
    """Yield (one-based line, rule) pairs for one Python cell."""
    lines = source.splitlines()
    if not lines:
        return
    if lines[0].lstrip().startswith("%%"):
        yield 1, "LP05"
        return
    # Parse valid Python first so shell-like lines in strings stay literal.
    try:
        tree = ast.parse(source)
    except SyntaxError:
        string_lines = set(_string_lines(source))
        for i, line in enumerate(lines):
            if i + 1 in string_lines:
                continue
            stripped = line.lstrip()
            target, _, value = stripped.partition("=")
            if target.rstrip().isidentifier() and value.lstrip().startswith("!"):
                lines[i] = line[:len(line) - len(stripped)] + "pass"
                yield i + 1, "LP01"
            elif stripped.startswith(("!", "%", "?")):
                if stripped.startswith("!"):
                    command = stripped[1:].strip().split()
                    yield i + 1, "LP04" if command[:1] in (["pip"], ["pip3"]) else "LP01"
                elif not stripped.startswith(("%pip ", "%matplotlib ")):
                    yield i + 1, "LP05"
                lines[i] = line[:len(line) - len(stripped)] + "pass"
        try:
            tree = ast.parse("\n".join(lines))
        except SyntaxError as exc:
            yield exc.lineno or 1, "LP07"
            return
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            prefix = (node.module or "") + "." if isinstance(node, ast.ImportFrom) else ""
            for alias in node.names:
                name = prefix + alias.name
                if name.split(".")[0] in {"subprocess", "multiprocessing", "tkinter", "winreg"}:
                    yield node.lineno, "LP03"
                if name == "google.colab" or name.startswith("google.colab."):
                    yield node.lineno, "LP06"
        if isinstance(node, ast.Call) and node.args:
            func = node.func
            name = getattr(func, "attr", getattr(func, "id", ""))
            arg = node.args[0]
            if name in {"open", "Path", "read_csv", "read_excel", "loadtxt", "savefig"}:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    path = arg.value
                    if path.startswith(("/", "~/")) or PureWindowsPath(path).is_absolute():
                        yield node.lineno, "LP02"


def inspect_book(book):
    if not isinstance(book, dict) or not isinstance(book.get("cells"), list):
        raise ValueError("expected a notebook with a cells array")
    for number, cell in enumerate(book["cells"], 1):
        if not isinstance(cell, dict) or "cell_type" not in cell:
            raise ValueError(f"invalid cell {number}")
        if cell["cell_type"] != "code":
            continue
        source = cell.get("source")
        if isinstance(source, list) and all(isinstance(s, str) for s in source):
            source = "".join(source)
        if not isinstance(source, str):
            raise ValueError(f"invalid source in cell {number}")
        for line, rule in sorted(set(scan(source))):
            yield dict(cell=number, line=line, rule=rule, advice=RULES[rule])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    files = set()
    for path in args.paths:
        if path.is_dir():
            files.update(p for p in path.rglob("*.ipynb") if ".ipynb_checkpoints" not in p.parts)
        else:
            files.add(path)
    if not files:
        parser.error("no notebooks found")
    reports = []
    status = 0
    for path in sorted(files):
        report = {"file": str(path)}
        try:
            report["findings"] = list(inspect_book(json.loads(path.read_text(encoding="utf-8-sig"))))
            if report["findings"]:
                status = max(status, 1)
        except (ValueError, OSError, RecursionError) as exc:
            report["error"] = str(exc)
            status = 2
        reports.append(report)
        if not args.json:
            print(path, report.get("error", ""))
            for item in report.get("findings", []):
                print("  cell {cell}, line {line} [{rule}] {advice}".format(**item))
    if args.json:
        print(json.dumps(reports, indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
