"""Compare contracts in two isolated checkouts of a pinned source revision."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def inventory(root):
    root = root.resolve()
    packages = {}
    declarations = {}
    tests = set()

    def read_manifest(manifest, module):
        obj = json.loads(manifest.read_bytes())
        if obj["schema"] != 1 or obj["module"] != module or not obj["tests"]:
            raise ValueError("unsupported manifest " + module)
        for test in obj["tests"]:
            path = (root / test["path"]).resolve()
            if root not in path.parents or not path.is_file():
                raise ValueError("missing test " + module)
            tests.add(test["path"])
        return obj

    for skill in sorted((root / "skills").glob("*/SKILL.md")):
        name = skill.parent.name
        manifest = skill.with_name("capability-manifest.json")
        version = None
        if manifest.is_file():
            obj = read_manifest(manifest, name)
            version = obj["version"]
            declarations[name] = obj
        elif name != "turn-boundary":
            raise ValueError("missing manifest " + name)
        packages[name] = version
    skill_tests = sorted(tests)
    core_packages = {}
    core_tests = set()
    for manifest in sorted((root / "core").glob("*/capability-manifest.json")):
        key = manifest.parent.relative_to(root).as_posix()
        module = {"core/executive": "core-executive", "core/gate": "gate"}[key]
        obj = read_manifest(manifest, module)
        core_packages[key] = obj["version"]
        core_tests.update(test["path"] for test in obj["tests"])
        declarations[key] = obj
    flows = json.loads((root / "core/gate/flows.json").read_bytes())
    if flows["version"] != 1 or len({f["id"] for f in flows["flows"]}) != len(flows["flows"]):
        raise ValueError("unsupported flow registry")
    return {"packages": packages, "core_packages": core_packages, "skill_tests": skill_tests,
            "core_tests": sorted(core_tests), "manifest_schema": 1,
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
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        hooks = base / "empty-hooks"
        hooks.mkdir()
        checkouts = []
        for name in ("first", "second"):
            checkout = base / name
            subprocess.run(["git", "-c", f"core.hooksPath={hooks}", "clone", "--shared",
                            "--no-checkout", "--quiet", str(ROOT), str(checkout)],
                           check=True, timeout=120)
            subprocess.run(["git", "-c", f"core.hooksPath={hooks}", "checkout", "--detach",
                            "--quiet", sha], cwd=checkout, check=True, timeout=120)
            checkouts.append(checkout)
        clean = checkouts[0]
        reference = inventory(clean)
        compare(reference, inventory(checkouts[1]))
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
