#!/usr/bin/env python3
# dashboard-measured-check.py — the measured station's senses.
#
# Scans memory/dashboard-fragments/*.json and reports every fragment whose
# parameters are not actually measured:
#   - placeholder strings: never / unmeasured / default / unknown / — / ? / …
#   - null values, empty strings, installed=false, hasState=false
#   - 0.00-placeholders: the string "0.00" (or "0.0") and float 0.0, which is
#     how the generators' numeric defaults land in JSON (E="0.0" etc.).
#     Integer 0 is NOT flagged: a measured count of zero (failed=0, Q=0) is
#     real data, and flagging it would make the station impossible to clear.
#   - stale: fragment file not regenerated within the bar, OR the fragment's
#     own data-as-of timestamp (same precedence the dashboard builder stamps
#     on the tab: lastUpdated, lastConsultedAt, lastRun, scoredAt, lastGate,
#     lastCycle, lastEvent, lastBeat; generatedAt/measuredAt/renderedAt win
#     when a generator stamps them) older than the bar. Writers re-emit stale
#     state into fresh files, so file mtime alone does not prove measurement.
#   - missing expected fragment (registry parsed from the dashboard builder),
#     malformed JSON, missing/empty id/html/script/data.
#
# One verdict per fragment, named by organ, so immune-patrol.sh can emit
#   - dashboard fragment <organ>: … — WARNING
# and immune-stations-update.py stations ONE cell per organ per patrol cycle:
# 1 cell yellow-green, 2 orange, 3 red/jam (immune_escalation.py scale).
# A fragment with five placeholders is one failing aspect, not instant red;
# it goes red by staying unrepaired across cycles, like every other aspect.
#
# Exit: 0 all measured+fresh, 1 violations found, 2 scanner cannot run
# (bad args / unreadable fragments dir). Absence of fragments is a violation,
# never health.
import argparse, glob, json, math, os, re, sys, time
from datetime import datetime, timezone

DEFAULT_MAX_AGE = 900  # 15 minutes, Cody's bar

# Fragment id -> organ name used for station cell accounting. Aligned with
# the organ names immune-patrol.sh already stations (organ <name> aspects).
ID_ORGAN = {
    "acc_conflict": "anterior-cingulate",
    "acc_error": "acc-error",
    "basal": "basal-ganglia",
    "executive": "executive-function",
    "immuneSystem": "immune-system",
    "memory_well": "memory-well",
    "mnemonic": "mnemonic-membrane",
    "prefrontal": "prefrontal-cortex",
    "self_mod": "self-mod-runner",
    "subconscious": "subconscious",
}

PLACEHOLDER_STRINGS = {
    "never", "unmeasured", "not measured", "not-measured", "no data",
    "no-data", "nodata", "no state", "no state yet", "unknown", "default",
    "placeholder", "tbd", "todo", "n/a", "na", "—", "–", "-", "--", "?",
    "??", "null", "not installed", "not yet", "pending measurement",
}
ZERO_STRING = re.compile(r"^0\.0+%?$")
# Free-text fields may legitimately be empty; an empty parameter may not.
PROSE_KEYS = {
    "note", "description", "reason", "mitigation", "trigger", "text",
    "detail", "context", "reasoning", "cue", "source", "title",
}
# Coordinates may legitimately be exactly 0.0.
ZERO_FLOAT_EXEMPT_KEYS = {"x", "y"}
AS_OF_KEYS = ("generatedAt", "measuredAt", "renderedAt", "lastUpdated",
              "lastConsultedAt", "lastRun", "scoredAt", "lastGate",
              "lastCycle", "lastEvent", "lastBeat")


def organ_of(fid):
    return ID_ORGAN.get(fid, fid)


def parse_ts(value):
    """ISO-8601 / epoch -> epoch seconds, or None if unparseable."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value) if value > 1e9 else None
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def short(value):
    s = json.dumps(value, ensure_ascii=False, default=str)
    return s if len(s) <= 60 else s[:57] + "..."


def walk(value, path, key, out):
    """Collect placeholder violations under data, recursively."""
    if isinstance(value, dict):
        for k, v in value.items():
            walk(v, "%s.%s" % (path, k), k, out)
        return
    if isinstance(value, list):
        for i, v in enumerate(value):
            walk(v, "%s[%d]" % (path, i), key, out)
        return
    if value is None:
        out.append((path, "unmeasured-null", value))
    elif isinstance(value, bool):
        if value is False and key in ("installed", "hasState"):
            out.append((path, "unmeasured-%s-false" % key, value))
    elif isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            out.append((path, "unmeasured-nonfinite", str(value)))
        elif value == 0.0 and key not in ZERO_FLOAT_EXEMPT_KEYS:
            out.append((path, "0.00-placeholder", value))
    elif isinstance(value, str):
        s = value.strip()
        low = s.lower()
        if low in PLACEHOLDER_STRINGS:
            out.append((path, "placeholder-%s" % low.replace(" ", "-"), value))
        elif ZERO_STRING.match(s):
            out.append((path, "0.00-placeholder", value))
        elif s == "" and key not in PROSE_KEYS:
            out.append((path, "unmeasured-empty", value))


def expected_ids(ws):
    """Registry ids from the dashboard builder, if present. The builder is
    the single source of truth for which tabs must exist; a registry tab
    with no fragment file is unmeasured, not absent-and-fine."""
    builder = os.path.join(ws, "core", "dashboard", "dashboard-builder.sh")
    ids = []
    try:
        for line in open(builder, encoding="utf-8", errors="replace"):
            m = re.match(r"^\d+\|([A-Za-z0-9_]+)\|", line.strip())
            if m:
                ids.append(m.group(1))
    except OSError:
        pass
    return ids


def scan(ws, max_age, now, expected=None):
    frag_dir = os.path.join(ws, "memory", "dashboard-fragments")
    results = {}  # organ -> result dict
    files = sorted(glob.glob(os.path.join(frag_dir, "*.json")))

    def result(fid):
        organ = organ_of(fid)
        return results.setdefault(organ, {
            "id": fid, "organ": organ, "file": None, "ageSeconds": None,
            "asOf": None, "violations": []})

    if not os.path.isdir(frag_dir) or not files:
        # One immune-system verdict, not one station per expected organ:
        # total absence is a single failure of the dashboard pipeline.
        r = result("immuneSystem")
        r["violations"].append(("dashboard-fragments", "unmeasured-no-fragments",
                                frag_dir))
        return list(results.values())

    seen_ids = {}
    for path in files:
        stem = os.path.splitext(os.path.basename(path))[0]
        try:
            frag = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            r = result(stem)
            r["file"] = path
            r["violations"].append((stem, "unmeasured-malformed-json", str(e)[:60]))
            continue
        if not isinstance(frag, dict):
            r = result(stem)
            r["file"] = path
            r["violations"].append((stem, "unmeasured-not-an-object", type(frag).__name__))
            continue
        fid = frag.get("id") if isinstance(frag.get("id"), str) and frag.get("id") else stem
        r = result(fid)
        r["file"] = path
        v = r["violations"]
        if fid in seen_ids:
            v.append(("id", "unmeasured-duplicate-id", fid))
        seen_ids[fid] = path
        if frag.get("id") != stem:
            v.append(("id", "unmeasured-id-mismatch",
                      "%s != %s" % (frag.get("id"), stem)))
        for field in ("html", "script"):
            if not isinstance(frag.get(field), str) or not frag[field].strip():
                v.append((field, "unmeasured-empty-%s" % field, frag.get(field)))
        # Fragment regeneration age.
        try:
            age = now - os.path.getmtime(path)
        except OSError as e:
            age = None
            v.append((stem, "unmeasured-unstatable", str(e)[:60]))
        r["ageSeconds"] = None if age is None else int(age)
        if age is not None and age > max_age:
            v.append((stem, "stale-fragment", "age=%ds bar=%ds" % (age, max_age)))
        elif age is not None and age < -max_age:
            v.append((stem, "stale-fragment-clock-skew", "age=%ds" % age))
        # Parameter values + data-as-of age.
        data = frag.get("data")
        if not isinstance(data, dict) or not data:
            v.append(("data", "unmeasured-empty-data", data))
            continue
        walk(data, "data", "", v)
        as_of_key = next((k for k in AS_OF_KEYS if k in data), None)
        if as_of_key is None:
            v.append(("data", "unmeasured-no-asof-timestamp",
                      "none of %s" % ",".join(AS_OF_KEYS)))
        else:
            raw = data[as_of_key]
            r["asOf"] = raw
            ts = parse_ts(raw)
            if ts is None:
                # A placeholder string here was already flagged by walk();
                # only add a verdict for values walk() let through.
                if not (isinstance(raw, str)
                        and raw.strip().lower() in PLACEHOLDER_STRINGS):
                    v.append(("data.%s" % as_of_key,
                              "unmeasured-unparseable-asof", raw))
            elif now - ts > max_age:
                v.append(("data.%s" % as_of_key, "stale-parameter",
                          "age=%ds bar=%ds" % (now - ts, max_age)))
            elif ts - now > max_age:
                v.append(("data.%s" % as_of_key, "stale-parameter-clock-skew",
                          "age=%ds" % (now - ts)))

    for fid in (expected if expected is not None else expected_ids(ws)):
        if fid not in seen_ids:
            r = result(fid)
            r["violations"].append((fid, "unmeasured-missing-fragment",
                                    "expected by dashboard registry"))
    return sorted(results.values(), key=lambda r: r["organ"])


def describe(r, cap=8):
    parts = ["%s [%s %s]" % (p, kind, short(val))
             for p, kind, val in r["violations"][:cap]]
    extra = len(r["violations"]) - cap
    if extra > 0:
        parts.append("+%d more" % extra)
    return "; ".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", default=None)
    ap.add_argument("--max-age-seconds", type=int, default=None)
    ap.add_argument("--now", type=float, default=None,
                    help="epoch seconds override (tests)")
    ap.add_argument("--expected", default=None,
                    help="comma-separated expected fragment ids (tests)")
    ap.add_argument("--format", choices=("text", "patrol", "json"),
                    default="text")
    a = ap.parse_args(argv)
    ws = (a.workspace or os.environ.get("WORKSPACE")
          or os.environ.get("BRAIN_WORKSPACE")
          or os.path.expanduser("~/workspace/harness"))
    max_age = a.max_age_seconds
    if max_age is None:
        env = os.environ.get("IMMUNE_FRAGMENT_MAX_AGE_SECONDS", "")
        max_age = int(env) if env.isdigit() else DEFAULT_MAX_AGE
    if max_age <= 0:
        print("dashboard-measured-check: max-age must be positive", file=sys.stderr)
        return 2
    now = a.now if a.now is not None else time.time()
    expected = (a.expected.split(",") if a.expected is not None else None)
    if expected == [""]:
        expected = []
    results = scan(ws, max_age, now, expected)
    bad = [r for r in results if r["violations"]]

    if a.format == "json":
        print(json.dumps({
            "checked": len(results), "violating": len(bad),
            "maxAgeSeconds": max_age,
            "fragments": [{**r, "violations": [
                {"path": p, "kind": k, "value": val}
                for p, k, val in r["violations"]]} for r in results],
        }, indent=1, ensure_ascii=False, default=str))
    elif a.format == "patrol":
        for r in results:
            if r["violations"]:
                print("- dashboard fragment %s: %s — WARNING"
                      % (r["organ"], describe(r)))
            else:
                print("- dashboard fragment %s: measured fresh age=%ss asof=%s"
                      % (r["organ"], r["ageSeconds"], r["asOf"]))
    else:
        for r in bad:
            print("PLACEHOLDER dashboard fragment %s (%s): %s"
                  % (r["organ"], r["id"], describe(r, cap=20)))
        print("dashboard-measured-check: %d/%d fragments measured fresh "
              "(bar %ds), %d violating"
              % (len(results) - len(bad), len(results), max_age, len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
