"""Compiles every shader in shaders.jsonl with Godot and adds the first error: python check.py <godot executable>"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

SCRIPT = r'''
extends SceneTree

class Errors extends Logger:
	var first := {}
	func _log_error(_function, _file, line, code, rationale, _notify, type, _backtraces):
		if type == ERROR_TYPE_SHADER and first.is_empty():
			first = {"line": line, "text": rationale if rationale else code}

func _init():
	var errors := Errors.new()
	OS.add_logger(errors)
	var out := FileAccess.open("res://out.jsonl", FileAccess.WRITE)
	for code in JSON.parse_string(FileAccess.get_file_as_string("res://in.json")):
		errors.first = {}
		var shader := Shader.new()
		shader.code = code
		shader.get_rid()  # compiles it; setting the code alone does not
		out.store_line(JSON.stringify(errors.first))
	out.store_line(JSON.stringify(Engine.get_version_info().string))
	quit()
'''


def unfit(code):
    """Why code cannot be compiled by itself; Godot gives no usable error for these."""
    code = re.sub(r"(?<!:)//[^\n]*|/\*.*?\*/", "", code, flags=re.S)  # "res://" is not a comment
    if not re.search(r"^\s*shader_type\b", code, re.M):
        return "no shader_type"
    if not re.match(r"(\s*#\s*(define|undef|if|ifdef|ifndef|elif|else|endif|include|pragma)\b[^\n]*)*\s*shader_type\b", code):
        return "shader_type is not first"
    include = re.search(r'^\s*#\s*include\s*"([^"\n]*)"', code, re.M)
    return f"needs {include[1]}" if include else None


def check(godot, codes):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "project.godot").write_text("config_version=5\n")
        (d / "check.gd").write_text(SCRIPT)
        (d / "in.json").write_text(json.dumps(codes))
        subprocess.run([godot, "--headless", "--path", str(d), "--script", "check.gd"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1800)
        *results, version = [json.loads(line) for line in (d / "out.jsonl").read_text("utf-8").splitlines()]
    if len(results) != len(codes):
        raise SystemExit(f"Godot stopped after {len(results)} of {len(codes)} shaders")
    return results, version


def main():
    file = Path("shaders.jsonl")
    rows = [json.loads(line) for line in file.read_text("utf-8").split("\n") if line]
    results, version = check(sys.argv[1], [r["code"] for r in rows])
    for row, e in zip(rows, results):
        row["error"] = unfit(row["code"]) or (f"line {int(e['line'])}: {' '.join(e['text'].split())}" if e else None)
    file.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8", newline="\n")
    print(version, sum(not r["error"] for r in rows), "of", len(rows), "compile")


if __name__ == "__main__":
    main()
