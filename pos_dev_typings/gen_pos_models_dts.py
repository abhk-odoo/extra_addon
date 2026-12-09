#!/usr/bin/env python3
"""Generate editor typings for the PoS models.

Scans every addon for classes registered in the "pos_available_models" registry
and writes pos_models.generated.d.ts, so that this.models["pos.config"] resolves
to a collection of PosConfig records in the editor.
It also writes declaration source maps, so that go to definition on a model name
or on a collection method opens the JS source instead of the declaration file.
Rerun it after adding a new PoS model; new methods need no rerun.
This folder is editor-only: the local jsconfig.json files include it, keep
strictNullChecks off and load the pos-dev-typings tsserver plugin from
node_modules; nothing here is loaded by Odoo.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ADDON_DIRS = [ROOT / "community" / "addons", ROOT / "enterprise", ROOT / "extra_addon"]
GENERATED = HERE / "pos_models.generated.d.ts"
HANDWRITTEN = HERE / "models.d.ts"
SHADOW_BASE = HERE / "shadow/base.d.ts"
RELATED_MODELS = ROOT / "community/addons/point_of_sale/static/src/app/models/related_models/index.js"
BASE = RELATED_MODELS.with_name("base.js")

REGISTER_RE = re.compile(r'\.category\(\s*"pos_available_models"\s*\)\s*\.add\(\s*\w+\.pythonModel\s*,\s*(\w+)')
B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def vlq(value):
    value = (-value << 1) | 1 if value < 0 else value << 1
    out = ""
    while True:
        digit, value = value & 31, value >> 5
        out += B64[digit | (32 if value else 0)]
        if not value:
            return out


def write_source_map(dts_path, mappings):
    """Write dts_path.map from mappings of (dts line, dts column, source path, source line, source column)."""
    sources = sorted({m[2] for m in mappings})
    by_line = {}
    for gen_line, gen_col, source, src_line, src_col in mappings:
        by_line.setdefault(gen_line, []).append((gen_col, sources.index(source), src_line, src_col))
    lines, prev_src, prev_line, prev_col = [], 0, 0, 0
    for gen_line in range(max(by_line, default=-1) + 1):
        segments, prev_gen_col = [], 0
        for gen_col, src, src_line, src_col in sorted(by_line.get(gen_line, [])):
            segments.append(vlq(gen_col - prev_gen_col) + vlq(src - prev_src) + vlq(src_line - prev_line) + vlq(src_col - prev_col))
            prev_gen_col, prev_src, prev_line, prev_col = gen_col, src, src_line, src_col
        lines.append(",".join(segments))
    Path(f"{dts_path}.map").write_text(json.dumps({
        "version": 3,
        "file": dts_path.name,
        "sources": [Path(s).relative_to(dts_path.parent, walk_up=True).as_posix() for s in sources],
        "names": [],
        "mappings": ";".join(lines),
    }), encoding="utf-8")


def find_models():
    entries = {}
    for addons in ADDON_DIRS:
        for path in sorted(addons.glob("*/static/src/**/*.js")):
            if HERE in path.parents:
                continue
            source = path.read_text(encoding="utf-8")
            if "pos_available_models" not in source:
                continue
            module = path.relative_to(addons).parts[0]
            rel = path.relative_to(addons / module / "static/src").with_suffix("")
            for class_name in REGISTER_RE.findall(source):
                match = re.search(
                    rf'^export class ({class_name})\b[^{{]*\{{.*?static pythonModel = "([^"]+)"', source, re.S | re.M
                )
                if not match:
                    print(f"skipped {class_name} in {path}: no exported class with pythonModel")
                    continue
                class_line = source.count("\n", 0, match.start(1))
                class_col = match.start(1) - source.rfind("\n", 0, match.start(1)) - 1
                # Keep the first class found: point_of_sale is scanned first, and other registrations
                # of the same model (e.g. in pos_enterprise) are separate classes for other bundles.
                entries.setdefault(match[2], (class_name, f"@{module}/{rel.as_posix()}", str(path), class_line, class_col))
    return entries


def find_python_models():
    """Models PoS loads without a JS class, pointing to the Python class that loads them, if any."""
    models = {}
    listed = set()
    for addons in ADDON_DIRS:
        # point_of_sale first, so its definition of a model wins over the ones extending it.
        paths = sorted(addons.glob("*/models/*.py"), key=lambda p: (p.relative_to(addons).parts[0] != "point_of_sale", p))
        for path in paths:
            source = path.read_text(encoding="utf-8")
            if "_load_pos_data" not in source:
                continue
            for body in re.findall(r"def _load_pos_data_models\(.*?(?=\n    (?:def |@)|\Z)", source, re.S):
                listed.update(re.findall(r"""['"]([a-z0-9_]+(?:\.[a-z0-9_]+)+)['"]""", body))
            for block in re.finditer(r"^class \w+\(.*?(?=^class |\Z)", source, re.S | re.M):
                if "def _load_pos_data_" not in block[0]:
                    continue
                match = re.search(r"""^    _(?:name|inherit) = ['"]([\w.]+)['"]""", block[0], re.M)
                if match:
                    start = block.start() + match.start(1)
                    line = source.count("\n", 0, start)
                    models.setdefault(match[1], (None, None, str(path), line, start - source.rfind("\n", 0, start) - 1))
    for model in listed:
        models.setdefault(model, (None, None, None, 0, 0))
    return models


def generate_models(entries):
    imports = ['    import { Base } from "@point_of_sale/app/models/related_models";']
    fields, mappings = [], []
    js_count = sum(1 for entry in entries.values() if entry[0])
    first_field_line = js_count + 5  # header, module line, Base import, class imports, blank, interface
    for i, (model, (class_name, import_path, path, class_line, class_col)) in enumerate(sorted(entries.items())):
        if class_name:
            alias = f"{class_name}_{i}"
            imports.append(f'    import {{ {class_name} as {alias} }} from "{import_path}";')
            fields.append(f'        "{model}": PosModel<{alias}>;')
        else:
            fields.append(f'        "{model}": PosModel<Base>;')
        if path:
            mappings.append((first_field_line + i, 8, path, class_line, class_col))
    GENERATED.write_text(
        "// Generated by gen_pos_models_dts.py, do not edit by hand.\n"
        'declare module "pos_models" {\n'
        + "\n".join(imports)
        + "\n\n    interface PosModels {\n"
        + "\n".join(fields)
        + "\n    }\n}\n"
        + f"//# sourceMappingURL={GENERATED.name}.map\n",
        encoding="utf-8",
    )
    write_source_map(GENERATED, mappings)


def map_collection_methods():
    """Point each member of the hand-written PosModel interface to its method in createRelatedModels."""
    source = RELATED_MODELS.read_text(encoding="utf-8").split("\n")
    start = source.index("    class Model {")
    end = source.index("    class Models {")
    definitions = {}
    for line_no in range(start, end):
        match = re.match(r"^        (?:get )?(\w+)\(", source[line_no])
        if match:
            definitions.setdefault(match[1], (line_no, match.start(1)))
    mappings = []
    for line_no, line in enumerate(HANDWRITTEN.read_text(encoding="utf-8").split("\n")):
        match = re.match(r"^        (?:readonly )?(\w+)", line)
        if match and match[1] in definitions:
            mappings.append((line_no, match.start(1), str(RELATED_MODELS), *definitions[match[1]]))
    write_source_map(HANDWRITTEN, mappings)


def map_shadow_base():
    """Point the members overridden in shadow/base.d.ts to their place in base.js."""
    source = BASE.read_text(encoding="utf-8").split("\n")
    targets = {}
    for line_no, line in enumerate(source):
        for name, pattern in (("Base", r"^export class (Base)\b"), ("models", r"^    get (models)\("), ("model", r"^        this\.(model) =")):
            match = re.match(pattern, line)
            if match:
                targets.setdefault(name, (line_no, match.start(1)))
    mappings = []
    for line_no, line in enumerate(SHADOW_BASE.read_text(encoding="utf-8").split("\n")):
        match = re.match(r"^(?:export declare class |    (?:get )?)(\w+)", line)
        if match and match[1] in targets:
            mappings.append((line_no, match.start(1), str(BASE), *targets[match[1]]))
    write_source_map(SHADOW_BASE, mappings)


def main():
    entries = find_python_models() | find_models()
    generate_models(entries)
    map_collection_methods()
    map_shadow_base()
    print(f"{len(entries)} models written to {GENERATED}")


if __name__ == "__main__":
    main()
