# Tasks: BET-001 FHIR R4 structure validator

## 0. Before writing code
- [ ] 0.1 Read the `## Invariants` of every capability this bet touches (and `_system`). Never write code that violates one; if one is in the way, stop and propose a spec delta instead (PDR-004).

## 1. Project
- [ ] 1.1 Create `package.blood` with `toolchain: "0.0.25"`, one field per line, and lock the `regex` and `verify` packages
- [ ] 1.2 Document the build, including `SDKROOT`, in the README

## 2. Rules
- [ ] 2.1 Pin the R4 definitions by address and SHA-256, with a download script
- [ ] 2.2 Test, then write, the rule generator, including SimpleQuantity and the VAL-10 corrections
- [ ] 2.3 Write `tests/rules_tests.blood` "INV-VAL-05 rules match the pinned HL7 definitions"

## 3. Validator (write each scenario's test before its code)
- [ ] 3.1 Reading input: VAL-03
- [ ] 3.2 Resource type: VAL-04
- [ ] 3.3 Paths and order: VAL-13
- [ ] 3.4 Unknown and duplicate fields: VAL-05
- [ ] 3.5 Cardinality and empty values: VAL-06, VAL-07
- [ ] 3.6 Primitive values and corrections: VAL-09, VAL-10
- [ ] 3.7 Primitive extensions: VAL-08
- [ ] 3.8 Choice types and nesting: VAL-11, VAL-12
- [ ] 3.9 Contained resources and skipped parts: VAL-02
- [ ] 3.10 Command, output and exit codes: VAL-01, VAL-14

## 4. Invariants
- [ ] 4.1 Write `tests/invariants_tests.blood` with one property test each for INV-VAL-01 to INV-VAL-04, using random bytes, random JSON and damaged valid resources
- [ ] 4.2 Test the built program too: exit codes, deep nesting and large files

## 5. Proof
- [ ] 5.1 Run HL7's 87 R4 Patient and Observation examples
- [ ] 5.2 Run the R4 Patient and Observation files in `fhir-test-cases`
- [ ] 5.3 Compare with the Java validator and publish every disagreement
- [ ] 5.4 Record the outcome in the bet's KPI review
