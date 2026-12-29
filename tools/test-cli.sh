#!/bin/sh
# Tests the built program, build/rhesus: exit codes, streams and hostile input.
set -u
cd "$(dirname "$0")/.."
bin="$PWD/build/rhesus"
dir="$(mktemp -d)"
trap 'rm -r "$dir"' EXIT
failed=0

# check NAME EXIT_CODE FIRST_LINE ARGS...   (FIRST_LINE is "-" when only standard error is expected)
check() {
    name=$1 want=$2 first=$3
    shift 3
    "$bin" "$@" > "$dir/out" 2> "$dir/err"
    got=$?
    line="$(head -n 1 "$dir/out")"
    ok=1
    [ "$got" = "$want" ] || ok=0
    if [ "$first" = "-" ]; then
        [ ! -s "$dir/out" ] && [ "$(wc -l < "$dir/err" | tr -d ' ')" = 1 ] || ok=0
    else
        [ "$line" = "$first" ] && [ ! -s "$dir/err" ] || ok=0
    fi
    if [ $ok = 1 ]; then echo "ok    $name"; else
        failed=1
        echo "FAIL  $name: exit $got, first line '$line', error '$(head -c 300 "$dir/err")'"
    fi
}

p='{"resourceType":"Patient"'
printf '%s}' "$p" > "$dir/valid.json"
printf '%s,"foo":1}' "$p" > "$dir/invalid.json"
printf '%s,"contained":[{"resourceType":"Organization"}]}' "$p" > "$dir/partial.json"
printf '%s' "$p" > "$dir/cut.json"
: > "$dir/empty.json"
head -c 1000000 /dev/zero > "$dir/zeros.json"
head -c 1000000 /dev/urandom > "$dir/random.json"
head -c 1000000 /dev/zero | tr '\0' '[' > "$dir/deep.json"
mkfifo "$dir/pipe.json"
# Exactly 64 MiB of valid JSON, and one byte more.
{ printf '%s}' "$p"; head -c $((67108864 - 26)) /dev/zero | tr '\0' ' '; } > "$dir/limit.json"
{ cat "$dir/limit.json"; printf ' '; } > "$dir/large.json"
# Hostile sizes: many unknown fields, many duplicates, a very long name, and many nulls.
python3 -I - "$dir" "$p" <<'P'
import sys
d, p = sys.argv[1:]
open(d + "/many.json", "w").write(p + "".join(f',"f{i}":1' for i in range(300000)) + "}")
open(d + "/same.json", "w").write(p + ',"active":true' * 300000 + "}")
open(d + "/long.json", "w").write(p + ',"' + "a" * 5000000 + '":1}')
open(d + "/nulls.json", "w").write(p + ',"name":[' + ",".join(["null"] * 1000000) + "]}")
open(d + "/pairs.json", "w").write(p + ',"name":[{' + ",".join(['"given":[null]'] * 200000) + "}]}")
P

check "valid" 0 "Rh+" "$dir/valid.json"
check "invalid" 1 "Rh-" "$dir/invalid.json"
check "partial" 3 "Rh+ (partial)" "$dir/partial.json"
check "no arguments" 2 -
check "two arguments" 2 - "$dir/valid.json" "$dir/valid.json"
check "missing file" 2 - "$dir/nothing.json"
check "missing file with a line break in its name" 2 - "$dir/no
thing.json"
check "directory" 2 - "$dir"
check "named pipe" 2 - "$dir/pipe.json"
check "device" 2 - /dev/zero
check "cut off" 2 - "$dir/cut.json"
check "empty" 2 - "$dir/empty.json"
check "zero bytes" 2 - "$dir/zeros.json"
check "random bytes" 2 - "$dir/random.json"
check "a million open brackets" 2 - "$dir/deep.json"
check "64 MiB" 0 "Rh+" "$dir/limit.json"
check "over 64 MiB" 2 - "$dir/large.json"
check "300,000 unknown fields" 1 "Rh-" "$dir/many.json"
check "300,000 duplicate fields" 1 "Rh-" "$dir/same.json"
check "5 MB field name" 1 "Rh-" "$dir/long.json"
check "a million nulls" 1 "Rh-" "$dir/nulls.json"
check "200,000 duplicate null arrays" 1 "Rh-" "$dir/pairs.json"
check "argument that is not UTF-8" 2 - "$(printf '%s/\377.json' "$dir")"

# The same file gives the same bytes, whatever the environment (INV-VAL-04).
"$bin" "$dir/many.json" > "$dir/a"
(cd / && env -i TZ=Asia/Tokyo LC_ALL=tr_TR.UTF-8 "$bin" "$dir/many.json") > "$dir/b"
if cmp -s "$dir/a" "$dir/b"; then echo "ok    same output in another environment"; else failed=1; echo "FAIL  same output in another environment"; fi
exit $failed
