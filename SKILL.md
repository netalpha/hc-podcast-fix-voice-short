---
name: hc-podcast-fix-voice-short
description: "Generate a source-grounded Chinese short-video slide package and local dual-host audio from a keyword or topic. Use when the user asks for the HC-prefixed NotebookLM workflow: research with NotebookLM/nlm, create a Chinese slide PDF/images without keeping PPTX files, remove the NotebookLM PDF watermark through notebooklmwatermark.com, prepare a compliant male-female dual-host dialogue, and synthesize local audio through Volcengine/Doubao bidirectional streaming TTS WebSocket API docs/6561/2532486 instead of the older podcast API or Doubao web UI. Requires jacob-bd/notebooklm-mcp-cli for NotebookLM operations and Volcengine TTS API credentials. Forbids fallback workflows when NotebookLM access is unavailable; browser Doubao generation is only an explicit manual fallback."
---

# HC NotebookLM + Volcengine Bidirectional TTS Slides

## Purpose

Turn a keyword or topic into a reusable content package:

1. NotebookLM research notebook with imported sources.
2. Source-grounded Simplified Chinese slide PDF.
3. Watermark-free slide PDF plus one image per slide for editing.
4. Compliant male-female dual-host dialogue based on the final slides.
5. Local audio generated through Volcengine/Doubao bidirectional streaming TTS.

Use this HC-prefixed skill when audio should use the newer Volcengine TTS WebSocket API:

- `https://www.volcengine.com/docs/6561/2532486?lang=zh`
- `wss://openspeech.bytedance.com/api/v3/tts/bidirection`

This API is TTS only. It does not generate podcast dialogue. Create and audit the dialogue locally in `audio/volcengine_nlp_texts.json`, then synthesize each turn with alternating male and female voices.

## Hard Requirements

NotebookLM work must use only the `nlm` CLI or `notebooklm-mcp` server installed from `jacob-bd/notebooklm-mcp-cli`.

Volcengine audio work must use the official API reference:

- `references/volcengine-bidirectional-tts-api.md`
- Official docs: https://www.volcengine.com/docs/6561/2532486?lang=zh

Hard stop instead of falling back when any of these fail:

- `notebooklm-mcp-cli` cannot be installed or updated.
- `nlm` or `notebooklm-mcp` is unavailable after installation.
- `nlm login --check` and `nlm login` cannot authenticate.
- Google/NotebookLM cannot be reached.
- NotebookLM research, source import, slide creation, studio polling, or artifact download fails in a way that cannot be recovered through `nlm` or `notebooklm-mcp`.
- Volcengine TTS credentials are missing when audio generation is requested.
- The Volcengine TTS API returns no audio bytes.

Do not replace NotebookLM with generic web search, manual browser operation, another NotebookLM integration, local-only slide generation, fabricated sources, or a mock deck. Do not use the Doubao web UI for audio generation unless the user explicitly asks for browser/manual fallback.

## Inputs

Required:

- `topic`: keyword or topic.

Optional:

- Source URLs/files supplied by the user.
- Output directory. Default to `<workspace>/outputs/`.
- Audio output format. Default: `mp3`.

## Output Directory and Packaging Rules

For each new topic run, create a dedicated output directory named with a date prefix plus a concise topic summary, not a generic timestamp or shared scratch folder.

Default root:

```shell
<workspace>/outputs/
```

Directory naming rule:

1. Prefix the directory name with the local date in `YYYY-MM-DD` format.
2. Summarize the topic into 4-10 short words.
3. Prefer readable lowercase pinyin/English medical keywords when practical; otherwise use concise Simplified Chinese.
4. Replace spaces and punctuation with `_`.
5. Remove unsafe filesystem characters: `/ \ : * ? " < > |`.
6. If the directory already exists, append `_2`, `_3`, etc. Do not overwrite prior topic outputs.

All files for that topic must stay inside that dedicated directory, including prompts, source notes, raw slide PDF, watermark-free exported PDF, slide images, contact sheet, dialogue JSON, audio, and response logs.

Do not download, create, keep, or report PPTX files in this workflow. NotebookLM slide output must be downloaded as PDF only.

Audio-related files must stay inside an `audio/` subdirectory:

```shell
<output_dir>/audio/
```

Put these files there:

- `volcengine_podcast_prompt.txt`
- `volcengine_nlp_texts.json`
- `podcast.mp3`
- `podcast.mp3.responses.jsonl`
- `podcast.mp3.texts.json`

Do not package or zip the skill after normal runs, testing, prompt updates, or small fixes. Only create or refresh a `.skill.zip` when the user explicitly asks to package/export/import the skill.

## Workflow

### 1. Verify NotebookLM Package and Auth

```shell
command -v nlm
command -v notebooklm-mcp
nlm --help >/dev/null
notebooklm-mcp --help >/dev/null
nlm login --check || nlm login
```

If unavailable, install/update:

```shell
uv tool install "git+https://github.com/jacob-bd/notebooklm-mcp-cli.git"
```

If authentication fails, stop.

### 2. Create Notebook and Import Sources

```shell
nlm notebook create "<topic> - 抖音中视频幻灯片"
```

If user provided sources, add them:

```shell
nlm source add <notebook_id> --url "https://..."
nlm source add <notebook_id> --file "<absolute_path_to_source.pdf>" --wait
nlm source add <notebook_id> --text "..." --title "补充资料"
```

If only a topic is provided, run NotebookLM research:

```shell
nlm research start "<topic>" --notebook-id <notebook_id> --mode deep
nlm research import <notebook_id> <task_id> --indices <trusted_indices> --timeout 600
```

Waiting rule: deep research is slow. After `research start`, wait about 4-5 minutes before the first status check:

```shell
nlm research status <notebook_id> --max-wait 0 --full
```

If still running, wait another 2-3 minutes before checking again. Use MCP `research_status` with `max_wait: 0` only as a low-noise fallback when the CLI status command hangs. Avoid tight loops.

Prefer reliable sources: peer-reviewed papers, PubMed/PMC, official clinical trial registries, official institutional pages, standards, public health agencies, and authoritative technical references.

### 3. Generate Slides

Read `references/prompt-pack.md`. Use its slide focus prompt exactly as the base and fill `{topic}`.

```shell
nlm slides create <notebook_id> --format detailed_deck --focus "<filled slide prompt>" --confirm
```

Waiting rule: slide deck generation is slow. After `slides create`, wait about 6-8 minutes before the first `studio status` check. If still `in_progress`, wait another 2-3 minutes before checking again. Use MCP `studio_status` for low-noise checks when possible.

Chinese language rule: the final slide PDF must be Simplified Chinese. If NotebookLM produces an English or mixed-language deck, revise visible text into Simplified Chinese while preserving source-grounded facts and layout:

```shell
nlm slides revise <artifact_id> --slide <slide_number> --confirm
```

Download and export only the corrected Chinese artifact as the final deck. If revision cannot make the deck Simplified Chinese, hard stop and report the failure.

### 4. Download PDF, Remove Watermark, and Export Assets

```shell
nlm download slide-deck <notebook_id> --output "<output_dir>/notebooklm_slides_raw.pdf" --format pdf
```

Read `references/notebooklm-watermark-removal.md`.

Open `https://www.notebooklmwatermark.com/`, upload `<output_dir>/notebooklm_slides_raw.pdf`, download the cleaned PDF, and save it as:

```shell
<output_dir>/<safe_topic>_assets/slides.pdf
```

If the watermark removal site cannot be reached or does not return a cleaned PDF, stop and report the raw PDF path. Do not continue with watermarked slide images.

Run:

```shell
"<python_with_pillow>" "<skill_dir>/scripts/export_deck_assets.py" \
  --pdf "<output_dir>/<safe_topic>_assets/slides.pdf" \
  --outdir "<output_dir>/<safe_topic>_assets" \
  --topic "<topic>"
```

Outputs:

- `slides.pdf`
- `slides/slide_01.png`, `slide_02.png`, etc.
- `contact_sheet.jpg`
- `doubao_input.pdf` for manual fallback/reference only

Verify slide count, file sizes, contact sheet visual sanity, and that the lower-right NotebookLM watermark is not visible in the cleaned PDF or rendered slide images.

### 5. Prepare Dialogue

Create `slide_summary.md` from the final slides. If PDF text is not extractable, inspect slide images and write one concise line per slide.

Generate a compliance prompt:

```shell
"<python>" "<skill_dir>/scripts/make_podcast_prompt.py" \
  --topic "<topic>" \
  --slide-summary "<path/to/slide_summary.md>" \
  --out "<output_dir>/audio/volcengine_podcast_prompt.txt"
```

Use that prompt to write `<output_dir>/audio/volcengine_nlp_texts.json` for direct TTS synthesis. The JSON must be a list of dialogue turns shaped exactly like:

```json
[
  {"speaker": "zh_male_liufei_uranus_bigtts", "text": "男主持人的一句话。"},
  {"speaker": "zh_female_yingyujiaoxue_uranus_bigtts", "text": "女主持人的一句话。"}
]
```

Dialogue requirements:

- Simplified Chinese only.
- The male and female voices must alternate naturally.
- Each turn must be under 300 Chinese characters.
- Total text should usually target 1.5-2 minutes for Douyin medium video.
- Base the dialogue on the final slide summary and confirmed NotebookLM sources.
- Do not invent statistics, efficacy, clinical conclusions, indications, dosing, or treatment advice.
- Do not include forbidden words: `治愈`, `修复`, `解决`, `排毒`.
- Use cautious phrasing such as `可能相关`, `需要医生判断`, `仍需更多研究`, `本内容仅作科普`.
- The final turn must be exactly:
  `今天聊的都是实验室里的前沿探索，不构成任何诊疗建议，大家的具体情况一定要以主治医生的判断为准。`

Validate before audio generation:

```shell
python3 -m json.tool "<output_dir>/audio/volcengine_nlp_texts.json" >/dev/null
python3 - "<output_dir>/audio/volcengine_nlp_texts.json" <<'PY'
import json, sys
p = sys.argv[1]
turns = json.load(open(p, encoding="utf-8"))
text = "\n".join(t["text"] for t in turns)
bad = [w for w in ["治愈", "修复", "解决", "排毒"] if w in text]
assert not bad, bad
assert "今天聊的都是实验室里的前沿探索，不构成任何诊疗建议，大家的具体情况一定要以主治医生的判断为准。" in text
assert all(len(t["text"]) <= 300 for t in turns)
assert all(t.get("speaker") and t.get("text") for t in turns)
PY
```

### 6. Generate Audio Through Volcengine Bidirectional TTS

Read `references/volcengine-bidirectional-tts-api.md` before calling the API.

Set credentials:

```shell
export VOLCENGINE_TTS_API_KEY="..."
export VOLCENGINE_TTS_RESOURCE_ID="seed-tts-2.0"
export VOLCENGINE_TTS_ENDPOINT="wss://openspeech.bytedance.com/api/v3/tts/bidirection"
export VOLCENGINE_TTS_VOICE_1="zh_male_liufei_uranus_bigtts"
export VOLCENGINE_TTS_VOICE_2="zh_female_yingyujiaoxue_uranus_bigtts"
```

Generate audio:

```shell
uv run --with websockets python "<skill_dir>/scripts/generate_volcengine_bidirectional_tts.py" \
  --nlp-texts "<output_dir>/audio/volcengine_nlp_texts.json" \
  --out "<output_dir>/audio/podcast.mp3"
```

This helper opens one short TTS session per audited dialogue turn, using that turn's `speaker` in both `StartSession` and `TaskRequest`. This avoids the session default voice locking the whole audio to the first/male voice. It does not use the older Volcengine podcast generation API.

After every audio attempt, explicitly check whether audio was actually returned:

```shell
ls -lh "<output_dir>/audio/podcast.mp3" "<output_dir>/audio/podcast.mp3.responses.jsonl"
```

Treat missing audio files, zero-byte files, tiny files, or logs containing only errors as failure. Report that the Volcengine TTS API returned no usable audio and include the response log path. Do not switch to browser generation unless the user asks.

### 7. Final Response

Return:

- NotebookLM notebook URL.
- Raw NotebookLM slide PDF path.
- Slide PDF path.
- Slide images directory path.
- Contact sheet path.
- Dialogue prompt path.
- Volcengine dialogue JSON path.
- Volcengine audio path.
- Volcengine response log path.
- Volcengine synthesized text log path.
- Any limitation, especially missing credentials, template mismatch, or no audio returned.

Keep medical/science outputs cautious. Do not imply clinical efficacy beyond the sources.

## Resource Files

- `references/prompt-pack.md`: slide design prompt and podcast red lines.
- `references/notebooklm-watermark-removal.md`: remove the NotebookLM lower-right PDF watermark through notebooklmwatermark.com.
- `references/volcengine-bidirectional-tts-api.md`: API configuration notes for the official Volcengine TTS document.
- `scripts/export_deck_assets.py`: render watermark-free slide PDF into slide images and contact sheet.
- `scripts/make_podcast_prompt.py`: generate the compliant dialogue prompt.
- `scripts/generate_volcengine_bidirectional_tts.py`: call Volcengine bidirectional TTS WebSocket API and write local audio.
