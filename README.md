# Subtitle Translate Skill

面向 Codex 的字幕翻译技能，支持将 `.srt`、`.vtt`、`.ass` 和 `.ssa` 字幕翻译为目标语言，同时严格保护时间轴、字幕编号、样式标签、说话人、URL、变量和换行。

English documentation is available below.

## 中文说明

### 特性

- 支持 SRT、WebVTT、ASS/SSA
- 自动检查时间码、cue ID、空翻译和结构变化
- 保护 HTML/ASS 标签、URL、占位符、说话人前缀和 `\\N` 换行
- 支持术语表（glossary）
- 支持 OpenAI-compatible Chat Completions API 批量翻译
- 支持离线 smoke test，便于验证安装和修改后的行为
- 尽量保留原文件编码和换行风格

### 安装到 Codex

将 `subtitle-translate/` 目录复制到 Codex skills 目录，或直接从本仓库安装：

```bash
git clone https://github.com/pengliangtian06-commits/subtitle-translate-skill.git
cp -R subtitle-translate-skill/subtitle-translate ~/.codex/skills/
```

安装后重新打开 Codex。用户提出“翻译这个 SRT/字幕文件”等请求时，技能会自动触发。

### 独立使用

先检查字幕结构：

```bash
python subtitle-translate/scripts/subtitle_translate.py inspect input.srt
```

使用 OpenAI-compatible API 翻译：

```bash
OPENAI_API_KEY="$OPENAI_API_KEY" \\
python subtitle-translate/scripts/subtitle_translate.py translate input.srt \\
  --target zh-Hans \\
  --output translated.srt \\
  --glossary terms.txt
```

也可以准备一个 cue ID 到译文的 JSON 文件，再执行结构安全应用：

```bash
python subtitle-translate/scripts/subtitle_translate.py apply input.srt \\
  --translations translations.json \\
  --output translated.srt
python subtitle-translate/scripts/subtitle_translate.py validate input.srt translated.srt
```

### 质量说明

该技能通过确定性结构校验降低字幕损坏风险，但任何自动翻译系统都不能承诺绝对无误。正式发布前应复核人名、术语、否定句、语气、俚语、敏感内容和上下文连续性。详见 [`quality.md`](subtitle-translate/references/quality.md)。

## English

### Overview

Subtitle Translate is a Codex skill for translating `.srt`, `.vtt`, `.ass`, and `.ssa` files while preserving subtitle structure and presentation metadata.

### Features

- SRT, WebVTT, ASS, and SSA parsing
- Structural validation for timestamps, cue IDs, empty results, and changed metadata
- Protection for HTML/ASS tags, URLs, placeholders, speaker prefixes, and literal `\\N` line breaks
- Optional glossary support for consistent terminology
- Batch translation through an OpenAI-compatible Chat Completions API
- Reproducible offline smoke test
- Preservation of source encoding and newline style where possible

### Installation

Clone the repository and copy the skill directory into your Codex skills directory:

```bash
git clone https://github.com/pengliangtian06-commits/subtitle-translate-skill.git
cp -R subtitle-translate-skill/subtitle-translate ~/.codex/skills/
```

Restart Codex after installation. The skill is intended to trigger for requests such as “translate this SRT file”.

### Standalone usage

Inspect a subtitle file before translation:

```bash
python subtitle-translate/scripts/subtitle_translate.py inspect input.srt
```

Translate with an OpenAI-compatible endpoint:

```bash
OPENAI_API_KEY="$OPENAI_API_KEY" \\
python subtitle-translate/scripts/subtitle_translate.py translate input.srt \\
  --target zh-Hans \\
  --output translated.srt \\
  --glossary terms.txt
```

For deterministic application of model output:

```bash
python subtitle-translate/scripts/subtitle_translate.py apply input.srt \\
  --translations translations.json \\
  --output translated.srt
python subtitle-translate/scripts/subtitle_translate.py validate input.srt translated.srt
```

### Accuracy and limitations

The validator prevents common structural regressions, but no automatic translation system can guarantee perfect linguistic accuracy. Human review is recommended for names, terminology, negation, tone, idioms, profanity, and continuity. See [`quality.md`](subtitle-translate/references/quality.md) for the review policy.

## License

Use and adapt this skill according to the license of the surrounding project and the services used for translation.
