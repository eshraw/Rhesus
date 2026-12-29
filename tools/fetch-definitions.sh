#!/bin/sh
# Downloads HL7's FHIR R4 (4.0.1) definitions and checks that they are the pinned files.
set -eu
dir="$(cd "$(dirname "$0")/.." && pwd)/definitions"
url="https://hl7.org/fhir/R4/definitions.json.zip"
mkdir -p "$dir"
curl -fsSL --max-time 300 -o "$dir/definitions.json.zip" "$url"
cd "$dir"
echo "ecd74b1d57d86869992b4171e490d1a3fcebb8877110756b73f7be0f7159f534  definitions.json.zip" | shasum -a 256 -c -
unzip -oq definitions.json.zip profiles-types.json profiles-resources.json
shasum -a 256 -c - <<'S'
13d3b9c75a23dd575b6c9cffa9fb5efce3871a4cc9bd8c92671ce1a50c19c064  profiles-types.json
d062516a420265da6d248e1d2b5d2a4aa9709c3c637807fe48e278054dffa114  profiles-resources.json
S
