# r4-validation Specification

## Purpose
Check the structure of one FHIR R4 (4.0.1) Patient or Observation in JSON, from the command line, and say what is wrong, where, and what was not checked.

This spec records only Rhesus's own choices. The FHIR rules themselves are at https://hl7.org/fhir/R4, mainly [JSON](https://hl7.org/fhir/R4/json.html), [data types](https://hl7.org/fhir/R4/datatypes.html), [extensibility](https://hl7.org/fhir/R4/extensibility.html), [Patient](https://hl7.org/fhir/R4/patient.html) and [Observation](https://hl7.org/fhir/R4/observation.html).

## ADDED Requirements

### Rule: INV-VAL-01 A resource is never reported as fully valid when part of it was not checked
- enforced-by: tests/invariants_tests.blood "INV-VAL-01 unchecked parts are always reported"
- source: BET-001
Plain `Rh+` means that every part of the document was checked for structure. Skipped content is named by its path, and the kinds of check Rhesus never does are listed with every verdict.

### Rule: INV-VAL-02 No input makes Rhesus crash or end without a readable result
- enforced-by: tests/invariants_tests.blood "INV-VAL-02 random and broken input never crashes"
- source: BET-001
Any bytes produce either a verdict (exit 0, 1 or 3) or a one-line error (exit 2). A Blood trap, a stack overflow or any other exit code breaks this rule.

### Rule: INV-VAL-03 Every problem names the path of the element it is about
- enforced-by: tests/invariants_tests.blood "INV-VAL-03 every problem path resolves in the input"
- source: BET-001
The path leads to the element in the input. For a missing element, its parent exists in the input.

### Rule: INV-VAL-04 The same input always gives the same output and exit code
- enforced-by: tests/invariants_tests.blood "INV-VAL-04 repeated runs are byte-identical"
- source: BET-001
Output does not depend on the time, locale, environment, network, file name or hash order.

### Rule: INV-VAL-05 Resource rules come only from HL7's R4 definitions and the listed corrections
- enforced-by: tests/rules_tests.blood "INV-VAL-05 rules match the pinned HL7 definitions"
- source: BET-001
No check is written by hand for a named resource. Any departure from the definitions is one of the corrections in VAL-10.

### Requirement: VAL-01 The command SHALL report the verdict in its output and exit code
`rhesus <file>` checks one file. Verdicts and problems go to standard output, errors to standard error. There is one problem per line, as `<path>: <message>`. At most 1,000 problems and 1,000 skipped parts are listed, followed by the number left out, so that a hostile file cannot exhaust memory.

| Result | First line | Exit code |
|---|---|---|
| Valid, everything checked | `Rh+` | 0 |
| No problem found, but part of the document was skipped | `Rh+ (partial)` | 3 |
| At least one problem | `Rh-` | 1 |
| Input could not be read or is not supported | no verdict, only an error | 2 |

#### Scenario: Valid patient
- **GIVEN** a file containing `{"resourceType":"Patient","birthDate":"1970-03-30"}`
- **WHEN** `rhesus patient.json` runs
- **THEN** the first line is `Rh+`
- **AND** the exit code is 0

#### Scenario: Smallest valid patient
- **WHEN** the input is `{"resourceType":"Patient"}`
- **THEN** the verdict is `Rh+`

#### Scenario: Several problems at once
- **WHEN** the input is `{"resourceType":"Patient","active":"yes","foo":1}`
- **THEN** the first line is `Rh-` and the exit code is 1
- **AND** both `Patient.active` and `Patient.foo` are reported

#### Scenario: Too many problems to list
- **WHEN** a Patient has 1,500 unknown fields
- **THEN** 1,000 problems are listed, followed by a line saying that 500 more were found
- **AND** the exit code is 1

#### Scenario: Wrong number of arguments
- **WHEN** `rhesus` runs with no file or with two files
- **THEN** a usage line is written to standard error and the exit code is 2

### Requirement: VAL-02 Every verdict SHALL say what was not checked
The last line of every verdict lists the checks Rhesus never does: terminology, profiles, invariants, reference targets, whether ids are unique, whether URLs are absolute, and narrative XHTML. These alone do not make a result partial. A contained resource of a type Rhesus does not support is skipped and does. Each skipped part is listed on its own line with its path and the reason, so that the reader can decide whether the result is good enough. When there are also problems, the exit code is 1.

#### Scenario: Checks that are never done
- **WHEN** a Patient with `"gender":"banana"` is checked
- **THEN** the verdict is `Rh+`
- **AND** the output says that terminology was not checked

#### Scenario: Contained resource of an unsupported type
- **GIVEN** a valid Patient whose `contained[0]` is an Organization
- **WHEN** it is checked
- **THEN** the first line is `Rh+ (partial)` and the exit code is 3
- **AND** the output names `Patient.contained[0]` as not checked, and says that `Organization` is not supported yet

#### Scenario: Contained resource of a supported type
- **GIVEN** an Observation whose `contained[0]` is a Patient with `"active":"yes"`
- **WHEN** it is checked
- **THEN** the verdict is `Rh-` with a problem at `Observation.contained[0].active`

#### Scenario: Problems and skipped content together
- **GIVEN** a Patient with an unknown field and a contained Organization
- **WHEN** it is checked
- **THEN** the verdict is `Rh-`, the exit code is 1 and the skipped resource is still named

### Requirement: VAL-03 Input that is not readable JSON SHALL be refused with a reason
JSON follows RFC 8259 strictly. The error gives the line and column where reading stopped. A UTF-8 byte order mark at the start is ignored. The limits are 128 levels of nesting and 64 MiB; anything beyond them is refused, never partly checked.

#### Scenario Outline: Unreadable input
- **WHEN** the input is <input>
- **THEN** no verdict is printed, a one-line error is written to standard error, and the exit code is 2

| input |
|---|
| a path that does not exist, or a directory |
| an empty file, or only whitespace |
| JSON cut off part-way, such as `{"resourceType":"Pat` |
| JSON with a comment or a trailing comma |
| two JSON documents in one file |
| bytes that are not valid UTF-8 |
| a string with half of a surrogate pair, such as `"\ud800"` |
| 129 nested arrays |
| a file larger than 64 MiB |

#### Scenario: Byte order mark
- **GIVEN** a valid Patient saved with a UTF-8 byte order mark
- **WHEN** it is checked
- **THEN** the verdict is `Rh+`

### Requirement: VAL-04 The resource type SHALL decide which rules apply
A document that is readable JSON but not a FHIR resource is invalid. A real R4 resource that Rhesus does not support gets no verdict, because nothing in it was checked.

#### Scenario Outline: Resource type
- **WHEN** the input is <input>
- **THEN** the result is <result>

| input | result |
|---|---|
| `[]`, `"Patient"` or `null` | `Rh-`, exit 1, path `(root)` |
| `{"id":"a"}` | `Rh-`, exit 1, `(root).resourceType` is missing |
| `{"resourceType":"Pateint"}` | `Rh-`, exit 1, not an R4 resource type |
| `{"resourceType":7}` | `Rh-`, exit 1, not a string |
| `{"resourceType":"Bundle","type":"collection"}` | exit 2, `Bundle` is not supported yet |

#### Scenario: Resource type is not first
- **WHEN** the input is `{"active":true,"resourceType":"Patient"}`
- **THEN** the verdict is `Rh+`

### Requirement: VAL-05 Unknown and duplicate fields SHALL be problems
FHIR lets applications ignore unknown fields; Rhesus always reports them. Names are case-sensitive and compared after JSON escapes are decoded. Every copy of a duplicate is checked.

#### Scenario Outline: Unknown fields
- **WHEN** a Patient contains <content>
- **THEN** a problem is reported at <path>

| content | path |
|---|---|
| `"nickname":"Al"` | `Patient.nickname` |
| `"BirthDate":"1970-03-30"` | `Patient.BirthDate` |
| `"name":[{"first":"Al"}]` | `Patient.name[0].first` |
| `"fhir_comments":["x"]` | `Patient.fhir_comments` |

#### Scenario: Duplicate key
- **WHEN** a Patient contains `"active":true,"active":false`
- **THEN** the verdict is `Rh-` with a duplicate reported at `Patient.active`

#### Scenario: Duplicate key hidden by an escape
- **WHEN** a Patient contains `"active":true,"\u0061ctive":true`
- **THEN** a duplicate is reported at `Patient.active`

#### Scenario: Duplicate resource type
- **WHEN** the input is `{"resourceType":"Observation","resourceType":"Patient"}`
- **THEN** a duplicate is reported at `(root).resourceType` and no resource rules are applied

### Requirement: VAL-06 Required elements and cardinality SHALL be enforced at every level
A required element is present if it has a value, or an `id` or extension in its `_` field. Children of an absent optional element are not required.

#### Scenario: Missing required elements
- **WHEN** the input is `{"resourceType":"Observation"}`
- **THEN** problems are reported at `Observation.code` and `Observation.status`

#### Scenario: Missing required element in a nested element
- **WHEN** a Patient contains `"communication":[{"preferred":true}]`
- **THEN** a problem is reported at `Patient.communication[0].language`

#### Scenario: Required element with only an extension
- **WHEN** an otherwise valid Observation has no `status` but has `"_status":{"extension":[{"url":"http://hl7.org/fhir/StructureDefinition/data-absent-reason","valueCode":"unknown"}]}`
- **THEN** no problem is reported for `Observation.status`

#### Scenario Outline: Array or single value
- **WHEN** a Patient contains <content>
- **THEN** a problem is reported at <path>

| content | path |
|---|---|
| `"name":{"family":"Chalmers"}` | `Patient.name` |
| `"birthDate":["1970-03-30"]` | `Patient.birthDate` |

#### Scenario: Element that a data type rules out
- **WHEN** an Observation contains `"referenceRange":[{"low":{"value":1,"comparator":"<"}}]`
- **THEN** a problem is reported at `Observation.referenceRange[0].low.comparator`, because `low` is a SimpleQuantity

### Requirement: VAL-07 Empty values and nulls SHALL be problems
`null` is allowed only as a placeholder in the paired arrays of VAL-08. A string containing only spaces is not empty.

#### Scenario Outline: Empty content
- **WHEN** a Patient contains <content>
- **THEN** a problem is reported at <path>

| content | path |
|---|---|
| `"name":[]` | `Patient.name` |
| `"name":[{}]` | `Patient.name[0]` |
| `"name":[null]` | `Patient.name[0]` |
| `"maritalStatus":{}` | `Patient.maritalStatus` |
| `"birthDate":null` | `Patient.birthDate` |
| `"name":[{"family":""}]` | `Patient.name[0].family` |

#### Scenario: Empty required object
- **WHEN** an Observation has `"code":{}`
- **THEN** `Observation.code` is reported once, as empty, and not also as missing

#### Scenario: Only spaces
- **WHEN** a Patient contains `"name":[{"text":" "}]`
- **THEN** the verdict is `Rh+`

### Requirement: VAL-08 Primitive extensions SHALL be checked together with their values
`_x` is allowed only next to a primitive element `x`, and holds an `id`, extensions or both. For a repeating primitive, `x` and `_x` have the same length when both are present, and no position is null in both. Resource ids, element ids and extension urls cannot have a `_` field.

#### Scenario Outline: Valid primitive extensions
- **WHEN** a Patient contains <content>
- **THEN** the verdict is `Rh+`

| content |
|---|
| `"birthDate":"1970-03-30","_birthDate":{"id":"a1"}` |
| `"_birthDate":{"extension":[{"url":"http://example.org/e","valueString":"Easter 1970"}]}` |
| `"name":[{"given":["Al",null],"_given":[null,{"id":"a2"}]}]` |
| `"name":[{"_given":[{"id":"a3"}]}]` |

#### Scenario Outline: Invalid primitive extensions
- **WHEN** a Patient contains <content>
- **THEN** a problem is reported at <path>

| content | path |
|---|---|
| `"_birthDate":{}` | `Patient._birthDate` |
| `"_birthDate":"x"` | `Patient._birthDate` |
| `"_birthDate":{"value":"1970"}` | `Patient._birthDate.value` |
| `"_birthDate":{"extension":[{"valueString":"x"}]}` | `Patient._birthDate.extension[0].url` |
| `"_maritalStatus":{"id":"a"}` | `Patient._maritalStatus` |
| `"_id":{"id":"a"}` | `Patient._id` |
| `"name":[{"given":["Al"],"_given":{"id":"a"}}]` | `Patient.name[0]._given` |
| `"name":[{"given":["Al","Bo"],"_given":[{"id":"a"}]}]` | `Patient.name[0]._given` |
| `"name":[{"given":["Al",null],"_given":[{"id":"a"},null]}]` | `Patient.name[0].given[1]` |

### Requirement: VAL-09 Primitive values SHALL have the right JSON type and format
Formats come from the regexes and maximum lengths in HL7's definitions, matched against the whole value. Where the text of the spec is stricter than the regex, the text wins: dates must exist in the calendar, whole numbers must fit in 32 bits, and base64 must be correctly padded. Leap seconds are allowed.

#### Scenario Outline: Dates
- **WHEN** a Patient has the birth date <value>
- **THEN** the verdict is <verdict>

| value | verdict |
|---|---|
| `"1970"` | `Rh+` |
| `"1970-03"` | `Rh+` |
| `"2024-02-29"` | `Rh+` |
| `"2023-02-29"` | `Rh-` |
| `"1970-13"` | `Rh-` |
| `"1970-3-30"` | `Rh-` |
| `"0000"` | `Rh-` |
| `"1970-03-30T10:00:00Z"` | `Rh-` |
| `" 1970-03-30"` | `Rh-` |
| `1970` | `Rh-` |

#### Scenario Outline: Date and time
- **WHEN** an otherwise valid Observation has the `effectiveDateTime` <value>
- **THEN** the verdict is <verdict>

| value | verdict |
|---|---|
| `"2015-02-07T13:28:17.239+02:00"` | `Rh+` |
| `"2016-12-31T23:59:60Z"` | `Rh+` |
| `"2015-02"` | `Rh+` |
| `"2015-02-07T13:28:17"` | `Rh-` |
| `"2015-02-07T13:28Z"` | `Rh-` |
| `"2015-02-07T24:00:00Z"` | `Rh-` |

#### Scenario Outline: Numbers
- **WHEN** <element> has the value <value>
- **THEN** the verdict is <verdict>

| element | value | verdict |
|---|---|---|
| `Observation.valueQuantity.value` (decimal) | `0.010` | `Rh+` |
| `Observation.valueQuantity.value` (decimal) | `1.0E-24` | `Rh+` |
| `Observation.valueQuantity.value` (decimal) | `3.14159265358979323846264338327950288` | `Rh+` |
| `Observation.valueQuantity.value` (decimal) | `"0.010"` | `Rh-` |
| `Patient.multipleBirthInteger` (integer) | `2147483647` | `Rh+` |
| `Patient.multipleBirthInteger` (integer) | `2147483648` | `Rh-` |
| `Patient.multipleBirthInteger` (integer) | `2.0` | `Rh-` |
| `Patient.photo[0].size` (unsignedInt) | `9223372036854775808` | `Rh-` |
| `Patient.telecom[0].rank` (positiveInt) | `0` | `Rh-` |

#### Scenario: Numbers are never rounded
- **GIVEN** two decimals that become equal as 64-bit floating point numbers
- **WHEN** they are checked
- **THEN** each is judged on the digits as written

#### Scenario Outline: Other primitives
- **WHEN** a Patient contains <content>
- **THEN** the verdict is <verdict>

| content | verdict |
|---|---|
| `"active":"true"` | `Rh-` |
| `"gender":" male"` | `Rh-` |
| `"implicitRules":"http://example.org/a b"` | `Rh-` |
| `"photo":[{"data":"SGVsbG8="}]` | `Rh+` |
| `"photo":[{"data":"SGVsbG8"}]` | `Rh-` |

### Requirement: VAL-10 Rhesus SHALL correct HL7's definitions only where this list says so
Each correction follows the text of the R4 spec, which the machine-readable definitions miss or contradict.

| Correction | Why |
|---|---|
| A resource `id` has the format of the `id` type | The definitions type it as a plain string, so any text would pass |
| `string` accepts all control characters | The regex rejects form feed and vertical tab, but the text only says they SHOULD NOT be used |
| `code` allows no whitespace except single spaces | The text says so; the regex also accepts a tab or line break between words |
| `markdown` rejects control characters other than tab, line feed and carriage return | The text says SHALL NOT; the regex accepts most of them |
| The stricter checks for dates, 32-bit integers and base64 in VAL-09 | The spec says that its regexes accept some invalid values |

#### Scenario Outline: Resource ids
- **WHEN** a Patient has the id <value>
- **THEN** the verdict is <verdict>

| value | verdict |
|---|---|
| `"pat-1.a"` | `Rh+` |
| `"bad-id_1"` | `Rh-` |
| `"bad-id 1"` | `Rh-` |
| 65 letters | `Rh-` |

#### Scenario: Element ids stay plain strings
- **WHEN** a Patient contains `"name":[{"id":"any_text","family":"Chalmers"}]`
- **THEN** the verdict is `Rh+`

#### Scenario: Tab in a code
- **WHEN** a Patient has `"gender":"a\tb"`
- **THEN** a problem is reported at `Patient.gender`

#### Scenario: Form feed in a string
- **WHEN** an otherwise valid Observation contains `"valueString":"page 1\fpage 2"`
- **THEN** the verdict is `Rh+`

### Requirement: VAL-11 Choice types SHALL allow one value of a listed type
A value and its own `_` field count as one.

#### Scenario Outline: Choice of value
- **WHEN** an otherwise valid Observation contains <content>
- **THEN** the result is <result>

| content | result |
|---|---|
| `"valueString":"positive"` | `Rh+` |
| `"valueQuantity":{"value":6.3,"unit":"mmol/l"}` | `Rh+` |
| `"valueString":"positive","_valueString":{"id":"v1"}` | `Rh+` |
| `"valueString":"positive","valueInteger":1` | `Rh-`, at `Observation.valueInteger` |
| `"value":"positive"` | `Rh-`, at `Observation.value`, saying that the type belongs in the name |
| `"valueDecimal":6.3` | `Rh-`, at `Observation.valueDecimal`, not an allowed type |
| `"valueQuantity":"6.3 mmol/l"` | `Rh-`, at `Observation.valueQuantity` |

### Requirement: VAL-12 Nested data types and extensions SHALL be checked to any depth
The same rules apply inside data types, backbone elements and extensions, up to the nesting limit in VAL-03.

#### Scenario: Problem deep inside a data type
- **WHEN** an Observation has `"code":{"coding":[{"system":"http://loinc.org","code":"15074-8","userSelected":"no"}]}`
- **THEN** a problem is reported at `Observation.code.coding[0].userSelected`

#### Scenario: Element defined by reference to another
- **WHEN** an Observation component has `"referenceRange":[{"lowest":{}}]`
- **THEN** a problem is reported at `Observation.component[0].referenceRange[0].lowest`

#### Scenario: Extension inside an extension
- **WHEN** a Patient has `"extension":[{"url":"http://example.org/a","extension":[{"valueCode":"x"}]}]`
- **THEN** a problem is reported at `Patient.extension[0].extension[0].url`

### Requirement: VAL-13 Paths SHALL use the names written in the JSON
A path starts with the resource type, or `(root)` when that is not known. Array positions start at 0. Primitive extensions keep their `_`, and choice elements keep their full name. A field name that is not a plain identifier is written as a quoted JSON string in brackets. Problems follow the order of the document; missing elements come after the other problems of their parent, in alphabetical order.

#### Scenario: Unusual field name
- **WHEN** a Patient contains a field named `a.b` followed by a line break
- **THEN** the path is `Patient["a.b\n"]` and the problem stays on one line

#### Scenario: Order of problems
- **WHEN** an Observation without `status` or `code` has an unknown field `foo`
- **THEN** the problems are listed as `Observation.foo`, `Observation.code`, `Observation.status`

### Requirement: VAL-14 Messages SHALL NOT repeat values from the resource
Problems say what was expected, not what was found, so that patient data does not end up in logs. Field names and resource types may be shown.

#### Scenario: Invalid birth date
- **WHEN** a Patient has `"birthDate":"30 March 1970"`
- **THEN** the message names `Patient.birthDate` and the expected date formats
- **AND** the output does not contain `30 March 1970`
