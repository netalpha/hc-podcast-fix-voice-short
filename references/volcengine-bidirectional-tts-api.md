# Volcengine Bidirectional TTS API Notes

Official reference:

- https://www.volcengine.com/docs/6561/2532486?lang=zh

Use this reference when generating local audio with the Volcengine/Doubao bidirectional streaming TTS API. This API is text-to-speech only; it does not generate or rewrite podcast dialogue. Create and audit the dual-host dialogue locally first, then synthesize each turn through TTS.

## Required Runtime Configuration

Read credentials from environment variables. Do not hard-code keys in the skill.

- `VOLCENGINE_TTS_API_KEY`: API key from Volcengine console > API Key management.
- `VOLCENGINE_TTS_RESOURCE_ID`: Model/resource id. Default used by the helper is `seed-tts-2.0`.
- `VOLCENGINE_TTS_ENDPOINT`: WebSocket endpoint. Default used by the helper is `wss://openspeech.bytedance.com/api/v3/tts/bidirection`.
- `VOLCENGINE_TTS_VOICE_1`: Male host voice. Default: `zh_male_liufei_uranus_bigtts`.
- `VOLCENGINE_TTS_VOICE_2`: Female host voice. Default: `zh_female_yingyujiaoxue_uranus_bigtts`.
- `VOLCENGINE_TTS_UID`: Optional user id sent in request payload. Default: `codex-notebooklm`.

## Official Protocol

The official document was verified from:

- `https://www.volcengine.com/api/doc/getDocDetail?DocumentID=2532486&LibraryID=6561`

The official page includes a downloadable protocol helper zip named `TTS Websocket Bidirection protocols.zip`. The API uses the same V1 binary event framing family as other Volcengine speech WebSocket APIs:

1. Connect to `wss://openspeech.bytedance.com/api/v3/tts/bidirection`.
2. Send `StartConnection` event `1`.
3. Wait for `ConnectionStarted` event `50`.
4. Send `StartSession` event `100` with a session id and the current turn's `speaker`.
5. Wait for `SessionStarted` event `150`.
6. Send one `TaskRequest` event `200` per dialogue turn.
7. Collect `TTSResponse` event `352` audio chunks until `TTSSentenceEnd` event `351`.
8. Send `FinishSession` event `102`.
9. Wait for `SessionFinished` event `152`.
10. Send `FinishConnection` event `2` and wait for `ConnectionFinished` event `52`.

## Headers

The helper script sends these WebSocket headers:

- `X-Api-Key: <VOLCENGINE_TTS_API_KEY>`
- `X-Api-Resource-Id: <VOLCENGINE_TTS_RESOURCE_ID>`
- `X-Api-Connect-Id: <generated uuid>`

Optional:

- `X-Control-Require-Usage-Tokens-Return: *`

The official docs also mention older-console authentication. Prefer the `X-Api-Key` flow unless the account explicitly requires legacy headers.

## Request Shape

For medical/science content, synthesize audited dialogue from `audio/volcengine_nlp_texts.json`. Do not ask this TTS endpoint to create podcast dialogue.

Each turn should be synthesized in its own short session. Put the selected `speaker` in both `StartSession` and `TaskRequest`; otherwise the API may keep using the voice chosen when the session started. Each `TaskRequest` should include the selected `speaker`, `text`, and `audio_params`:

```json
{
  "event": "TaskRequest",
  "namespace": "BidirectionalTTS",
  "user": {"uid": "codex-notebooklm"},
  "req_params": {
    "speaker": "zh_male_liufei_uranus_bigtts",
    "text": "单轮不超过 300 字。",
    "audio_params": {
      "format": "mp3",
      "sample_rate": 24000,
      "speech_rate": 0,
      "pitch": 0,
      "loudness_rate": 0
    },
    "additions": "{\"explicit_language\":\"zh-cn\",\"disable_markdown_filter\":true,\"aigc_watermark\":false}"
  },
  "request": {
    "reqid": "uuid-001",
    "operation": "submit"
  }
}
```

Supported audio formats in the official docs include `mp3`, `pcm`, `ogg_opus`, and `wav`. The docs recommend `pcm` for streaming scenarios; this skill keeps `mp3` as the default because the deliverable is a local short-video audio file.

## Output Handling

The helper writes:

- The streamed audio file, normally `podcast.mp3`.
- A JSONL response log next to the audio file for audit/debugging.
- A `.texts.json` file containing the exact audited dialogue turns that were synthesized.

Hard stop if no audio bytes are returned. Do not silently fall back to Doubao web UI unless the user explicitly asks for a manual/browser fallback.
