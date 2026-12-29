"""Builds the comparison corpus from HL7's public R4 examples and fhir-test-cases.

Usage: python3 corpus.py EXAMPLES_ZIP TEST_CASES_DIR OUT_DIR

Takes every JSON file whose resource type is Patient or Observation, and every JSON file listed as
an R4 test that is not readable JSON. Files are copied byte for byte. Nothing is left out by hand.
"""
import json, os, sys, zipfile

WANTED = ("Patient", "Observation")


def kind(data):
    try:
        value = json.loads(data.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        return "unreadable"
    return value.get("resourceType") if isinstance(value, dict) else None


def main(examples, cases, out):
    os.makedirs(out)
    index = {}

    def add(name, source, data):
        with open(os.path.join(out, name), "wb") as f:
            f.write(data)
        index[name] = {"source": source, "type": kind(data), "tests": []}

    with zipfile.ZipFile(examples) as z:
        for n in sorted(z.namelist()):
            if n.endswith(".json") and kind(z.read(n)) in WANTED:
                add("ex--" + n.replace("/", "--"), "examples-json.zip/" + n, z.read(n))

    base = os.path.join(cases, "validator")
    with open(os.path.join(base, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    for suite in manifest["suites"]:
        for sub in suite["suites"]:
            if sub["version"] != "4.0":
                continue
            for test in sub["tests"]:
                path = os.path.join(base, test["file"])
                if not path.endswith(".json") or not os.path.exists(path):
                    continue
                name = "tc--" + test["file"].replace("/", "--")
                if name not in index:
                    with open(path, "rb") as f:
                        data = f.read()
                    if kind(data) not in WANTED + ("unreadable",):
                        continue
                    add(name, "fhir-test-cases/validator/" + test["file"], data)
                index[name]["tests"].append(suite["name"] + "/" + test["name"])

    with open(out.rstrip("/") + ".json", "w") as f:
        json.dump(index, f, indent=1, sort_keys=True)
    counts = {}
    for name, entry in index.items():
        key = (name[:2], entry["type"])
        counts[key] = counts.get(key, 0) + 1
    print(len(index), "files", counts)


main(*sys.argv[1:])
