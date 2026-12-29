# Rhesus

A FHIR validator written in [Blood](https://github.com/anomalyco/blood). It checks the structure of FHIR R4 (4.0.1) Patient and Observation resources in JSON.

```console
$ rhesus patient.json
Rh-
Patient.birthDate: expected a real date as YYYY, YYYY-MM or YYYY-MM-DD
Patient.contact[0].nickname: unknown field of Patient.contact
Not checked: terminology, profiles, invariants, reference targets, unique ids, absolute URLs, narrative XHTML
```

| First line | Meaning | Exit code |
|---|---|---|
| `Rh+` | No structure problems | 0 |
| `Rh-` | At least one problem, each listed with its path | 1 |
| none, only an error | The input could not be read, or its resource type is not supported yet | 2 |
| `Rh+ (partial)` | No problems found, but some contained resources were skipped. Each is listed. | 3 |

Messages never repeat values from the resource, so patient data does not end up in logs.

Rhesus is not a full FHIR validator. The last line of every result says what it does not check.

## Build

You need [Blood](https://github.com/anomalyco/blood) 0.0.25, which `package.blood` pins.

```sh
blood pkg fetch
blood build -o build/rhesus
```

If the build fails with `ld: tapi error ... unknown architecture arm64e.x1`, point it at an older macOS SDK:

```sh
export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

## Test

```sh
tools/fetch-definitions.sh   # HL7's definitions, needed once by the rule table tests
blood test --release
tools/test-cli.sh            # tests build/rhesus, so build it first
```

## How it works

The rules are not written by hand. `src/generate.blood` turns HL7's R4 definitions into the table in `src/r4_table.blood`, and `src/check.blood` compares a document with that table. To add a resource, add its name to `SUPPORTED` in `src/generate.blood` and run:

```sh
blood run rhesus.generate.main
```

## How well it works

See [the comparison with HL7's Java validator](docs/comparison.md), which lists every disagreement. To repeat it, get HL7's [R4 examples](https://hl7.org/fhir/R4/examples-json.zip), a clone of [fhir-test-cases](https://github.com/FHIR/fhir-test-cases) and the [Java validator](https://github.com/hapifhir/org.hl7.fhir.core/releases), then use the scripts in `tools/compare` in this order: `corpus.py`, `mutate.py`, `run.py` (once for each folder) and `report.py`.

The decisions behind it are in [`oprim/`](oprim/).
