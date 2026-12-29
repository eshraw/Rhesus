---
status: decided
lane: now
rank: 10
blocked_by: []
outcomes:
  - id: in_scope_verdicts_explained_pct
    name: "In-scope verdicts explained (%)"
    baseline: 0
    target: 100
    timeframe: "by 2027-01-12"
    launch_date: null
    source:
      type: manual
    segment: null
---
# Decision: BET-001 Build a FHIR R4 structure validator for Patient and Observation

## Status
- Date: 2026-12-29
- Owner: Eshane
- Review date: 2027-01-12

## Door type
- [x] 2-way door (reversible — safe to try, easy to undo)
- [ ] 1-way door (hard to reverse — requires higher confidence before committing)

## Why now
- Fast local validator: HL7's official validator is a Java program; we want a small native command-line tool, with no JVM, for quick structure checks.
- A project needs FHIR structure checks. Open question: which project, and what does it need first?
- Learning and portfolio: learn FHIR and Blood, and have a finished public project to show.

## Scope
- In: FHIR R4 (4.0.1), JSON only. Structure checks on Patient and Observation: unknown fields, required fields, cardinality, data types, primitive formats, choice types such as value[x], and nested datatypes.
- Out: terminology, custom profiles, FHIRPath invariants, XML, R5, resolving references.

## Alternatives considered
- Use HL7's Java validator as is: rejected because it needs a JVM.

## Expected outcomes
- In-scope verdicts explained: 0% (nothing exists yet) -> 100% by 2027-01-12. A verdict is explained when it matches HL7's Java validator, or is a listed disagreement where the FHIR R4 spec supports Rhesus. Corpus: HL7's 87 R4 Patient and Observation examples, plus the in-scope R4 cases from fhir-test-cases.

## Kill criteria / rollback trigger
- Kill the bet if, on 2027-01-12, in-scope agreement with HL7's Java validator is below 90%, or any false "Rh+" is still unfixed. A false "Rh+" is a file Rhesus passes that has an in-scope problem according to the FHIR R4 spec.

## Links
- PDRs: None
- Spec (delta): oprim/bets/BET-001-build-a-fhir-r4-structure-validator-for/specs/r4-validation/spec.md

## Outcome
### 2026-12-29 KPI review

**Reviewed by:** <reviewer> (numbers filled in by Claude Code, not yet confirmed)

| Metric | Baseline | Target | Actual | Status |
|--------|----------|--------|--------|--------|
| In-scope verdicts explained (%) | 0 | 100 | 100 | hit |

- 340 files: 333 agree with HL7's Java validator (97.9%). The other 7 (2 different verdicts, 5 Java crashes) are listed in `docs/comparison.md`, each judged in favour of Rhesus.
- Kill criteria: agreement is above 90%. One false "Rh+" was found (tab or line break in a code) and fixed. None is known to remain.
- The scope list and the judgments were written by Claude Code and need a human check.

#### Decision quality
<notes>

#### Actions
- [ ] Record the verdict: close the bet as done or killed
