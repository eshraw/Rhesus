# Rhesus

**A small FHIR® validator, written in [Blood](https://github.com/anomalyco/blood).** Yes, that is why it is called Rhesus. Good files are `Rh+`, bad files are `Rh-`.

Rhesus is a command-line tool that checks the structure of FHIR R4 (4.0.1) Patient and Observation resources in JSON. It is a native program, so it needs no JVM, and it does not use the network.

> [!WARNING]
> **This is a hobby project. Do not use it to decide whether clinical data is safe or correct.** It covers two resource types and only their structure, and Blood itself is pre-alpha. For real work, use [HL7's Java validator](https://github.com/hapifhir/org.hl7.fhir.core).

## Example

Save this as `patient.json`:

```json
{
  "resourceType": "Patient",
  "birthDate": "2023-02-30",
  "contact": [{ "nickname": "Al" }]
}
```

```console
$ rhesus patient.json
Rh-
Patient.birthDate: expected a real date as YYYY, YYYY-MM or YYYY-MM-DD
Patient.contact[0].nickname: unknown field of Patient.contact
Not checked: terminology, profiles, invariants, reference targets, unique ids, absolute URLs, narrative XHTML
```

Every problem has the path of the element it is about. Messages describe the expected format and do not repeat the values in the file, which helps to keep patient data out of logs. Unknown field names do appear, because they are part of the path.

## Results

| First line | Meaning | Exit code |
|---|---|---|
| `Rh+` | No structure problems | 0 |
| `Rh-` | At least one problem, each listed with its path | 1 |
| none, only an error | The input could not be read, or its resource type is not supported yet | 2 |
| `Rh+ (partial)` | No problems found, but some contained resources were skipped. Each is listed. | 3 |

Verdicts go to standard output and errors go to standard error.

## What it checks

| Checked | Not checked |
|---|---|
| Unknown, duplicate and missing fields | Terminology: `"gender": "banana"` is `Rh+` |
| Single values and arrays | Profiles, such as US Core |
| Data types and primitive formats, including real calendar dates | FHIRPath invariants |
| Choice types, such as `value[x]` | Whether references lead anywhere |
| Extensions, including those on primitives (`_birthDate`) | Unique ids and absolute URLs |
| Contained Patients and Observations | Narrative XHTML |

Bundles, other resource types, XML and other FHIR versions are not supported. Each run checks one file of up to 64 MiB.

## Build

1. [Install Blood](https://github.com/anomalyco/blood#get-started). `package.blood` pins version 0.0.25.
2. Build Rhesus:

   ```sh
   git clone https://github.com/eshraw/rhesus.git
   cd rhesus
   blood pkg fetch
   blood build -o build/rhesus
   ```

3. Check a file:

   ```sh
   build/rhesus patient.json
   ```

If the build fails on macOS with `ld: tapi error ... unknown architecture arm64e.x1`, point it at an older SDK:

```sh
export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

## How it works

No rule is written by hand for a particular resource. Rhesus turns HL7's own definitions into a table, then compares each file with that table.

```mermaid
flowchart LR
    defs["HL7's R4 definitions"] -->|generate.blood| table["Rule table<br>r4_table.blood"]
    file["JSON file"] -->|read.blood| tree["JSON tree"]
    tree --> check["check.blood"]
    table --> check
    check -->|run.blood| verdict["Verdict and exit code"]
```

The table is committed, so you only need HL7's definitions to run its tests or to change it. To add a resource type, add its name to `SUPPORTED` in `src/generate.blood` and run:

```sh
tools/fetch-definitions.sh
blood run rhesus.generate.main
```

## Test

```sh
tools/fetch-definitions.sh   # HL7's definitions, needed once by the rule table tests
blood test --release
tools/test-cli.sh            # tests build/rhesus, so build it first
```

## How it compares with the Java validator

On structure checks alone, Rhesus and HL7's Java validator 7.0.11 gave the same result for:

- **333 of 340 files (97.9%)** from HL7's examples and test cases. In 5 of the other 7, the Java validator crashed.
- **790 of 800 files (98.8%)** made by adding one random defect to an HL7 example.

[The full comparison](docs/comparison.md) lists every disagreement and every kind of Java error that was left out as out of scope. Claude Code chose that scope and judged each disagreement in favour of Rhesus. No person has reviewed those decisions yet, so corrections are welcome.

<details>
<summary>Repeat the comparison</summary>

You need Python 3, Java and:

- HL7's [R4 examples](https://hl7.org/fhir/R4/examples-json.zip)
- a clone of [fhir-test-cases](https://github.com/FHIR/fhir-test-cases)
- the [Java validator](https://github.com/hapifhir/org.hl7.fhir.core/releases)

Run the scripts in `tools/compare` in this order: `corpus.py`, `mutate.py`, `run.py` (once for each folder) and `report.py`. Each one explains its arguments at the top of the file. `report.py` reads the results of `run.py` from `build/compare.json` for HL7's files and `build/mutants.json` for the damaged ones.

</details>

## Project files

- [`src/`](src/) is the validator, and [`tests/`](tests/) has a test for each scenario in the spec.
- [`oprim/`](oprim/) holds the decisions, spec and design, written with [oprim](https://github.com/eshraw/open-product-primer).

## License

Rhesus is under the [MIT License](LICENSE). The rule table is generated from the [FHIR R4 specification](https://hl7.org/fhir/R4/license.html), which HL7 publishes under CC0.

HL7® and FHIR® are registered trademarks of Health Level Seven International, and their use does not imply endorsement by HL7. Rhesus is an independent project.
