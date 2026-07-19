---
name: subtitle-translate
description: Translate SRT, WebVTT, and ASS/SSA subtitle files while preserving timing, cue numbering, markup, speaker labels, line breaks, and encoding. Use when the user asks to translate, localize, proofread, or batch-convert subtitles. The workflow uses a deterministic parser, protected-token checks, glossary support, and a final structural validation pass; it reports uncertain cues instead of silently changing them.
---

# Subtitle Translate

Use this skill for subtitle localization. Accuracy means semantic fidelity plus a byte-safe subtitle structure: never change timestamps, cue order, style tags, forced line breaks, or speaker/position metadata.

## Workflow

1. Identify the input format from the extension and inspect encoding. Read `references/quality.md` for language, profanity, and line-length policy. Ask for target language, tone, glossary, and whether to translate SDH captions; infer only when unambiguous.
2. Run the bundled parser before translation:
   `python scripts/subtitle_translate.py inspect INPUT`
   This reports cue count, encoding, overlaps, malformed timestamps, and protected tokens.
3. Translate cue text in batches. Prefer the model available in the host environment. Give it the source/target language, glossary, and the exact JSON cue IDs; require JSON only. Keep HTML/ASS tags, URLs, variables, speaker prefixes, and `\\N` unchanged. Do not translate sound-effect brackets unless requested.
4. Apply the model JSON with:
   `python scripts/subtitle_translate.py apply INPUT --translations translations.json --output OUTPUT`
   The script rejects missing/extra IDs, changed timestamps, duplicate IDs, and altered protected tokens. It supports SRT, VTT, and ASS/SSA.
5. Run `python scripts/subtitle_translate.py validate INPUT OUTPUT` and review its report. Re-translate any cue flagged for placeholder loss, suspiciously large length change, or an empty result. Deliver the translated file and the validation report.

## Automatic API mode

For a standalone run, use `translate` instead of manually preparing JSON:

`OPENAI_API_KEY=... python scripts/subtitle_translate.py translate INPUT --target zh-Hans --output OUTPUT --glossary terms.txt`

The script uses an OpenAI-compatible Chat Completions endpoint (override with `OPENAI_BASE_URL`) and `OPENAI_MODEL` (default `gpt-4o-mini`). Never put API keys in files or command history. For high-stakes publication, use a stronger model and human review; no automatic system can guarantee “无误”.

## Output rules

- Preserve UTF-8 unless the source has a detectable BOM/legacy encoding; keep the source newline convention where possible.
- Keep subtitle line length and reading speed within the policy in `references/quality.md`; split at natural phrase boundaries only.
- Preserve a final newline and original VTT header/ASS event formatting.
- Do not overwrite the input unless explicitly requested. Use a new output path by default.

## Resources

- `scripts/subtitle_translate.py`: parser, validator, JSON application, and API batch translator.
- `references/quality.md`: translation and QA policy.
