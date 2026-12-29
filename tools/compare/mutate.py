"""Makes damaged copies of HL7's R4 Patient and Observation examples, each with one defect.

Usage: python3 tools/compare/mutate.py COUNT OUT_DIR   (from the repository root)

The same COUNT always gives the same files. The defects are chosen without looking at Rhesus.
"""
import copy, json, os, random, sys


class Raw(str):
    """A number or fragment that must be written exactly as it is."""


def dump(v):
    if isinstance(v, Raw):
        return str(v)
    if isinstance(v, dict):
        return "{" + ",".join(json.dumps(k.split("\0")[0]) + ":" + dump(x) for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ",".join(map(dump, v)) + "]"
    return json.dumps(v)


def places(v, found, path=()):
    """Every (container, key, path) in a document."""
    items = v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ()
    for k, x in list(items):
        found.append((v, k, path + (k,)))
        places(x, found, path + (k,))
    return found


BAD_TEXT = ["", " ", " x", "x ", "a  b", "a\tb", "2023-02-30", "2024-02-29", "1970-13", "0000", "1970", "1970-1-1",
            "2015-02-07T13:28:17", "2015-02-07T13:28:17Z", "2015-02-07T13:28Z", "2015-02-07T24:00:00Z",
            "2016-12-31T23:59:60Z", "2015-02-07T13:28:17+14:30", "10:00", "24:00:00", "SGVsbG8", "SGVsbG8=",
            "bad_id", "x" * 65, "http://example.org/a b", "true", "1.0"]
BAD_NUMBER = ["0", "-1", "-0", "1.0", "1.50", "1e2", "1E-400", "2147483647", "2147483648", "0.10000000000000000000001"]


def damage(doc, rng):
    where = [p for p in places(doc, []) if p[2] != ("resourceType",)]
    kind = rng.choice(["delete", "rename", "null", "empty-object", "empty-array", "wrap", "unwrap", "text",
                       "number", "boolean", "add", "duplicate", "underscore", "underscore-bad", "pair", "choice"])
    rng.shuffle(where)
    for box, key, _ in where:
        v, named = box[key], isinstance(box, dict)
        if kind == "delete" and named: del box[key]
        elif kind == "rename" and named: box[key[0].upper() + key[1:]] = box.pop(key)
        elif kind == "null": box[key] = None
        elif kind == "empty-object" and isinstance(v, dict): box[key] = {}
        elif kind == "empty-array" and isinstance(v, list): box[key] = []
        elif kind == "wrap" and not isinstance(v, list): box[key] = [v]
        elif kind == "unwrap" and isinstance(v, list): box[key] = v[0]
        elif kind == "text" and isinstance(v, str) and key != "div": box[key] = rng.choice(BAD_TEXT)
        elif kind == "number" and isinstance(v, (int, float, Raw)) and not isinstance(v, bool): box[key] = Raw(rng.choice(BAD_NUMBER + ['"7"']))
        elif kind == "boolean" and isinstance(v, bool): box[key] = rng.choice(["true", 1, 0, "yes"])
        elif kind == "add" and isinstance(v, dict): v[rng.choice(["foo", "value", "id", "comparator", "text", "resourceType"])] = rng.choice(["x", 1, True, {"id": "a"}])
        elif kind == "duplicate" and named: box[key + "\0"] = copy.deepcopy(v)
        elif kind == "underscore" and named and not isinstance(v, (dict, list)) and not key.startswith("_"):
            box["_" + key] = {"extension": [{"url": "http://hl7.org/fhir/StructureDefinition/data-absent-reason", "valueCode": "unknown"}]}
            if rng.random() < 0.5: del box[key]
        elif kind == "underscore-bad" and named and not key.startswith("_"): box["_" + key] = rng.choice([{}, "x", None, [], {"foo": 1}, {"id": "a"}, [{"id": "a"}], [None]])
        elif kind == "pair" and named and isinstance(v, list) and all(isinstance(x, str) for x in v): box["_" + key] = rng.choice([[None], [None, {"id": "a"}], [{"id": "a"}], [{"id": "a"}] * len(v)])
        elif kind == "choice" and named and key.startswith(("value", "effective", "deceased", "multipleBirth")) and key != "value":
            stem = next(s for s in ("value", "effective", "deceased", "multipleBirth") if key.startswith(s))
            box[stem + rng.choice(["String", "Boolean", "Decimal", "Integer", "DateTime", "Period", "foo"])] = rng.choice(["x", True, 1, "2020"])
        else: continue
        return kind
    return None


def main(count, out):
    corpus = "build/corpus"
    names = [n for n in sorted(os.listdir(corpus)) if n.startswith("ex--") and os.path.getsize(f"{corpus}/{n}") < 20000]
    os.makedirs(out)
    rng, made = random.Random(4), 0
    while made < int(count):
        name = rng.choice(names)
        with open(f"{corpus}/{name}", encoding="utf-8") as f:
            doc = json.load(f, parse_float=Raw, parse_int=Raw)
        doc.pop("text", None)  # The narrative is not checked and makes the files hard to read.
        kind = damage(doc, rng)
        if kind:
            with open(f"{out}/m{made:04}-{kind}--{name[4:]}", "w", encoding="utf-8") as f:
                f.write(dump(doc))
            made += 1


main(*sys.argv[1:])
