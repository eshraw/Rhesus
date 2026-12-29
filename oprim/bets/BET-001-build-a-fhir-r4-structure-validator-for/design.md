# Design: BET-001 FHIR R4 structure validator
Invariants touched: INV-VAL-01, INV-VAL-02, INV-VAL-03, INV-VAL-04, INV-VAL-05

## Approach
1. **Generate rules.** A Blood tool reads HL7's `profiles-types.json` and `profiles-resources.json` (R4 4.0.1) and writes one rule table: types, elements, cardinality, allowed types, formats and the names of all R4 resources. The table is committed. The definitions are not: their download address and SHA-256 are.
2. **Read.** Bytes become a JSON tree, or an error with a line and column.
3. **Check.** One generic walker compares the tree with the table and collects problems and skipped parts.
4. **Report.** One function turns those into output and an exit code.

Reading, checking and reporting are pure functions. Only `main` touches files, so tests can cover everything else in memory.

## Key decisions
- **JSON reader: Blood's `std.json.Value`.** It keeps duplicate keys, field order and the exact text of numbers. Rhesus adds three things around it: it ignores a byte order mark, rejects half surrogate pairs (`std.json` 0.0.25 accepts them), and turns byte offsets into lines and columns.
- **Formats: Blood's `regex` package**, running HL7's patterns on whole values. `\s` means ASCII whitespace.
- **SimpleQuantity:** the generator applies the one data type profile that these rules use, because it removes `comparator`.
- **Duplicate detection** sorts the keys of large objects. Blood's normal `Map` can be made very slow by hostile keys, and `std.SecureMap` needs a random source, which would work against INV-VAL-04.
- **JSON form of a primitive** follows its base type. HL7 types `positiveInt` and `unsignedInt` as strings, but both derive from `integer`.
- **Adding a resource** means adding its name to the generator's list and regenerating.

## Alternatives considered
- Load the definitions at run time: always in step with HL7, but slow to start and needs a 38 MB download beside the program.
- Write rules by hand: rejected by INV-VAL-05.
- Use HL7's JSON Schema: it does not cover everything in scope, such as calendar dates, and gives poor paths.

## Comparison with HL7's Java validator
- Pin the validator version. Turn terminology off.
- Run every R4 Patient and Observation file in HL7's examples and in `fhir-test-cases`, with no profiles or other test settings applied.
- Sort the Java validator's messages into in scope and out of scope with a committed list. An unlisted message counts as in scope until someone classifies it.
- Exit code 2 counts as rejected.
- List every disagreement, including Rhesus's own mistakes, with the spec section that decides it.

## Risks
- Blood is pre-alpha. The version is pinned to 0.0.25.
- On macOS SDKs that fail with `arm64e.x1`, `SDKROOT` must point to an older SDK. MacOSX26.5 works.
- A regex on a long string could be slow. Test with values of 1 MB.
