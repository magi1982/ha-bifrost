"""Print the Python requirements of Home Assistant components and their dependencies (for the bridge tests in CI).

The bridge imports `homeassistant.components.bluetooth`; its libraries are not part of the test package.
Usage: pip install $(python tools/ha_component_reqs.py bluetooth)
"""

from __future__ import annotations

import json
import sys
from importlib.util import find_spec
from pathlib import Path


def requirements(names: list[str]) -> list[str]:
    spec = find_spec("homeassistant")
    if spec is None or spec.origin is None:
        raise SystemExit("Home Assistant is not installed")
    comps = Path(spec.origin).parent / "components"
    todo, seen, out = list(names), set(), []
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        manifest = comps / name / "manifest.json"
        if not manifest.is_file():
            continue
        data = json.loads(manifest.read_text(encoding="utf-8"))
        out += [r for r in data.get("requirements", []) if r not in out]
        todo += data.get("dependencies", [])
    return out


if __name__ == "__main__":
    print("\n".join(requirements(sys.argv[1:] or ["bluetooth"])))
