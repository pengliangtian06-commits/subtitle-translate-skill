#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
printf '1\n00:00:01,000 --> 00:00:03,000\n<i>Hello</i> %%s \\\\N world\n' > "$tmp/in.srt"
printf '{"1":"<i>你好</i> %%s \\\\N 世界"}' > "$tmp/t.json"
python "$root/scripts/subtitle_translate.py" apply "$tmp/in.srt" --translations "$tmp/t.json" --output "$tmp/out.srt" >/dev/null
python "$root/scripts/subtitle_translate.py" validate "$tmp/in.srt" "$tmp/out.srt" | grep -q '"ok": true'
echo 'subtitle-translate smoke test passed'
