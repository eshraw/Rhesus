"""Compares the results in build/compare.json and writes docs/comparison.md.

Usage: python3 tools/compare/report.py [--draft RESULT_JSON]   (from the repository root)

Every disagreement needs an entry in tools/compare/judgments.json that says who is right and why.
Without one, the report is not written. --draft prints the disagreements instead.
"""
import json, re, sys

HERE = "tools/compare/"
BASE = re.compile(r"\(from http://hl7\.org/fhir/StructureDefinition/([A-Za-z]+)\|4\.0\.1\)")


def base_types():
    table = open("src/r4_table.blood", encoding="utf-8").read()
    return set(re.findall(r'TypeRule \{ name: "([A-Za-z]+)"', table))


def in_scope(issue, out, types):
    if issue["severity"] not in ("error", "fatal"):
        return False
    if issue["id"] == "Validation_VAL_Profile_Minimum":
        source = BASE.search(issue["text"])
        return not source or source.group(1) in types
    return issue["id"] not in out and "#" not in (issue["id"] or "")


def java_element(issue):
    """The Java validator's path in Rhesus's terms: the parent for a missing element, no `_`."""
    path = re.sub(r"/\*.*?\*/|\[url=.*?\]", "", issue["path"] or "")
    return re.sub(r"\.ofType\(([a-zA-Z])(\w*)\)", lambda m: m[1].upper() + m[2], path)


def rhesus_element(line):
    path, message = line.split(": ", 1)
    path = path.replace("(root)", "").replace("._", ".")
    # The Java validator reports unknown, missing and duplicate fields at the parent.
    if message.startswith(("unknown", "required", "duplicate")):
        path = path.rsplit(".", 1)[0]
    return path


def same_place(a, b):
    """Whether two paths name one element, or an element and its parent. `[x]` stands for any type."""
    a, b = ([re.sub(r"\[x\]", "", p) for p in path.split(".")] for path in (a, b))
    if abs(len(a) - len(b)) > 1:
        return False
    return all(x == y or (y and x.startswith(y)) or (x and y.startswith(x)) for x, y in zip(a, b))


def compare(result, draft=False):
    data = json.load(open(result))
    out = json.load(open(HERE + "scope.json"))["out"]
    types = base_types()
    rows, silent, details, partial = [], [], [], []
    used, both_reject, both_accept = {}, 0, 0
    for name, r in sorted(data.items()):
        ours, theirs = r["rhesus"], r["java"]
        assert ours["code"] in (0, 1, 2, 3), name
        scoped = [i for i in theirs["issues"] if in_scope(i, out, types)]
        for i in theirs["issues"]:
            if i["severity"] in ("error", "fatal") and i not in scoped:
                used[i["id"]] = used.get(i["id"], 0) + 1
        rejects = ours["code"] in (1, 2)
        lines = [l for l in ours["out"].splitlines()[1:] if not l.startswith(("Skipped:", "Not checked:"))]
        said = {"rhesus": lines or [ours["err"].strip() or "Rh+"], "java": [f"{i['path']}: {i['text']}" for i in scoped]}
        if ours["code"] == 3:
            partial.append(name)
        if "crash" in theirs:
            silent.append((name, said, theirs["crash"]))
        elif rejects != bool(scoped):
            rows.append((name, said))
        else:
            both_reject += rejects
            both_accept += not rejects
            if ours["code"] == 1:
                a = {rhesus_element(l) for l in lines}
                b = {java_element(i) for i in scoped}
                only_ours = sorted(x for x in a if not any(same_place(x, y) for y in b))
                only_theirs = sorted(y for y in b if not any(same_place(x, y) for x in a))
                if only_ours or only_theirs:
                    details.append((name, said, only_ours, only_theirs))
    total = len(data)
    print(f"{total} files: both accept {both_accept}, both reject {both_reject}, disagree {len(rows)}, Java crashed {len(silent)}")
    if draft:
        for title, group in (("DISAGREE", rows), ("CRASH", silent), ("DETAIL", details)):
            for g in group:
                print(f"== {title} {g[0]}")
                print("   rhesus:", *g[1]["rhesus"], sep="\n     ")
                print("   java:", *g[1]["java"], sep="\n     ")
                if len(g) > 2:
                    print("   more:", g[2:])
        print("partial:", partial)
        return
    return rows, silent, details, partial, used, both_accept, both_reject, total


def section(title, result, intro):
    """One corpus as Markdown. Stops if a disagreement has no judgment."""
    rows, silent, details, partial, used, accept, reject, total = compare(result)
    judgments = json.load(open(HERE + "judgments.json"))

    def judge(name):
        for key in (name, name.split("-")[0]):
            if key in judgments:
                return judgments[key]
        raise SystemExit(f"no judgment for {name}")

    agree = accept + reject - len(details)
    text = [f"## {title}", "", intro, "", "| Result | Files |", "|---|---|",
            f"| Both find no in-scope problem | {accept} |",
            f"| Both find problems, in the same places | {reject - len(details)} |",
            f"| Both find problems, in different places | {len(details)} |",
            f"| Different verdicts | {len(rows)} |",
            f"| The Java validator crashed | {len(silent)} |",
            f"| **Total** | **{total}** |", "",
            f"Agreement: {agree} of {total} ({100 * agree / total:.1f}%), counting crashes as disagreements.", ""]
    if rows or silent or details:
        text += ["| File | Rhesus | Java validator | Who is right | Why |", "|---|---|---|---|---|"]
        clean = lambda lines: "<br>".join(x.replace("|", "\\|") for x in lines) or "no in-scope problem"
        for group in (rows, silent, details):
            for item in group:
                who, link, why = judge(item[0])
                java = "crashed: " + item[2] if group is silent else clean(item[1]["java"])
                text.append(f"| `{item[0]}` | {clean(item[1]['rhesus'])} | {java} | {who} | {why} [Source]({link}) |")
        text.append("")
    if partial:
        text += ["Rhesus called these files partial, because they contain resources of types it does not support yet: "
                 + ", ".join(f"`{p}`" for p in partial) + ".", ""]
    return text, used


def write():
    scope = json.load(open(HERE + "scope.json"))
    one, used = section("HL7's examples and test cases", "build/compare.json",
        "Every R4 Patient and Observation file in HL7's published examples (87 files) and in "
        "[fhir-test-cases](https://github.com/FHIR/fhir-test-cases) (253 files, including 9 that are not readable JSON). "
        "The profiles and settings that some of the test cases ask for were not applied.")
    two, more = section("Damaged examples", "build/mutants.json",
        "800 copies of HL7's examples, each with one random defect, made by `tools/compare/mutate.py`. "
        "Few of HL7's own files break a structure rule, so this is the harder test.")
    for k, n in more.items():
        used[k] = used.get(k, 0) + n
    text = ["# Rhesus compared with HL7's Java validator", "",
            "Generated by `tools/compare/report.py`. Do not edit.", "",
            "- Java validator: version 7.0.11, FHIR 4.0.1, terminology off (`-tx n/a`), no network",
            "- Only structure checks are compared. The last table lists every kind of Java error that was left out, and why. An error of a kind not listed there counts as in scope.",
            "- Places are compared too. A problem reported at an element and one reported at its parent count as the same place.",
            "- All data is public or synthetic.", ""] + one + two
    text += ["## Found by this comparison", "",
             "Rhesus accepted a tab or line break inside a `code`, because HL7's regex does. The spec's text allows only single spaces. This was a false `Rh+`. It is fixed, and has a test (VAL-10).", "",
             "## Java errors left out", "", "| Message | Times | Why it is out of scope |", "|---|---|---|"]
    base = "from a profile that the validator applies by itself, not from a base definition"
    for k, n in sorted(used.items(), key=lambda x: (-x[1], x[0])):
        why = scope["out"].get(k) or (base if k == "Validation_VAL_Profile_Minimum" else "FHIRPath invariant")
        text.append(f"| `{k.replace('http://hl7.org/fhir/StructureDefinition/', '')}` | {n} | {why} |")
    open("docs/comparison.md", "w").write("\n".join(text) + "\n")
    print("wrote docs/comparison.md")


if __name__ == "__main__":
    if "--draft" in sys.argv:
        compare(sys.argv[2], True)
    else:
        write()
