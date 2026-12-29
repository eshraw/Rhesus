"""Runs HL7's Java validator and Rhesus on every file in a folder and saves both results.

Usage: python3 tools/compare/run.py VALIDATOR_JAR JAVA_HOME_DIR FOLDER RESULT_JSON   (from the repository root)

JAVA_HOME_DIR keeps the validator's package cache out of your home folder. A file that crashes the
Java validator stops its whole batch, so the crash is recorded and the batch runs again without it.
"""
import concurrent.futures, json, os, re, subprocess, sys, tempfile

CORPUS = os.path.abspath(sys.argv[3])


def issue(raw):
    ids = [x.get("valueCode") or x.get("valueString") for x in raw.get("extension", []) if x["url"].endswith("message-id")]
    return {
        "severity": raw["severity"],
        "id": ids[0] if ids else None,
        "path": (raw.get("expression") or [None])[0],
        "text": raw.get("details", {}).get("text", ""),
    }


def java(jar, home, names):
    results, names = {}, list(names)
    with tempfile.TemporaryDirectory() as tmp:
        while names:
            out = os.path.join(tmp, "out.json")
            if os.path.exists(out):
                os.remove(out)
            log = subprocess.run(
                ["java", f"-Duser.home={home}", "-Duser.language=en", "-Duser.country=US", "-jar", jar]
                + [os.path.join(CORPUS, n) for n in names]
                + ["-version", "4.0.1", "-tx", "n/a", "-no-http-access", "-show-message-ids", "-output", out],
                capture_output=True, text=True,
            ).stdout
            if os.path.exists(out):
                bundle = json.load(open(out))
                for entry in bundle["entry"] if bundle["resourceType"] == "Bundle" else [{"resource": bundle}]:
                    r = entry["resource"]
                    file = next(x["valueString"] for x in r["extension"] if x["url"].endswith("operationoutcome-file"))
                    results[os.path.basename(file)] = {"issues": [issue(i) for i in r.get("issue", [])]}
                missing = set(names) - set(results)
                if missing:
                    raise SystemExit(f"no Java result for {missing}")
                break
            started = re.findall(r"^  Validate (.+)$", log, re.M)
            cause = re.search(r"^org\.hl7\.fhir\.exceptions\.FHIRException: (.+)$", log, re.M)
            if not started or not cause:
                raise SystemExit("the Java validator failed:\n" + log[-3000:])
            crashed = os.path.basename(started[-1].strip())
            results[crashed] = {"crash": cause.group(1), "issues": []}
            names.remove(crashed)
    return results


def rhesus(name):
    p = subprocess.run(["build/rhesus", os.path.join(CORPUS, name)], capture_output=True, text=True)
    return {"code": p.returncode, "out": p.stdout, "err": p.stderr.replace(CORPUS + "/", "")}


def main(jar, home, _, result):
    names = sorted(os.listdir(CORPUS))
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        halves = [pool.submit(java, jar, home, names[i::3]) for i in range(3)]
        ours = {n: rhesus(n) for n in names}
        theirs = {}
        for h in halves:
            theirs.update(h.result())
    with open(result, "w") as f:
        json.dump({n: {"rhesus": ours[n], "java": theirs[n]} for n in names}, f, indent=1)
    print(len(names), "files;", sum("crash" in r for r in theirs.values()), "crashed the Java validator")


main(*sys.argv[1:])
