"""Compare a checkout with a clean Git archive of the same source revision."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def inventory(root):
    packages = {}
    declarations = {}
    tests = set()
    for skill in sorted((root / "skills").glob("*/SKILL.md")):
        name = skill.parent.name
        manifest = skill.with_name("capability-manifest.json")
        version = None
        if manifest.is_file():
            obj = json.loads(manifest.read_bytes())
            if obj["schema"] != 1 or obj["module"] != name or not obj["tests"]:
                raise ValueError("unsupported manifest " + name)
            version = obj["version"]
            declarations[name] = obj
            for test in obj["tests"]:
                path = (root / test["path"]).resolve()
                if root not in path.parents or not path.is_file():
                    raise ValueError("missing test " + name)
                tests.add(test["path"])
        elif name not in ("mnemonic-membrane", "immune-system-memory"):
            raise ValueError("missing manifest " + name)
        packages[name] = version
    flows = json.loads((root / "core/gate/flows.json").read_bytes())
    if flows["version"] != 1 or len({f["id"] for f in flows["flows"]}) != len(flows["flows"]):
        raise ValueError("unsupported flow registry")
    return {"packages": packages, "skill_tests": sorted(tests), "manifest_schema": 1,
            "flow_version": flows["version"], "flows": len(flows["flows"]),
            "normalized_digest": fingerprint([packages, declarations, flows])}


def compare(expected, observed):
    if expected != observed:
        keys = set(expected["packages"]) | set(observed["packages"])
        changed = sorted(k for k in keys if k not in expected["packages"]
                         or k not in observed["packages"] or expected["packages"][k] != observed["packages"][k])
        raise ValueError("contract mismatch " + repr(changed))


def main():
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    archive = subprocess.check_output(["git", "archive", sha, "skills", "tests", "core/gate/flows.json"], cwd=ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        clean = Path(tmp).resolve()
        with tarfile.open(fileobj=io.BytesIO(archive)) as data:
            data.extractall(clean, filter="data")
        reference = inventory(clean)
        compare(reference, inventory(ROOT))
        for name, value in [("skills/immune-system-memory/SKILL.md", None),
                            ("core/gate/flows.json", {"version": 99}),
                            ("skills/insula-memory/capability-manifest.json", {"schema": 99})]:
            path = clean / name
            before = path.read_bytes()
            try:
                if value is None:
                    path.unlink()
                else:
                    path.write_text(json.dumps(value), encoding="utf-8")
                compare(reference, inventory(clean))
            except ValueError:
                pass
            else:
                raise RuntimeError("negative control accepted " + name)
            finally:
                path.write_bytes(before)
        compare(reference, inventory(clean))
    print(json.dumps({"source": sha, "negative_controls_rejected": 3, **reference}, sort_keys=True))


if __name__ == "__main__":
    main()
