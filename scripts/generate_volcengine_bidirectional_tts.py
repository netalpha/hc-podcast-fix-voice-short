#!/usr/bin/env python3
"""Generate dual-host audio through Volcengine bidirectional TTS WebSocket."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import struct
import uuid
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path


DEFAULT_ENDPOINT = "wss://openspeech.bytedance.com/api/v3/tts/bidirection"
DEFAULT_RESOURCE_ID = "seed-tts-2.0"
DEFAULT_VOICE_1 = "zh_male_liufei_uranus_bigtts"
DEFAULT_VOICE_2 = "zh_female_yingyujiaoxue_uranus_bigtts"


class MsgType(IntEnum):
    FullClientRequest = 0b0001
    FullServerResponse = 0b1001
    AudioOnlyServer = 0b1011
    Error = 0b1111


class MsgFlag(IntEnum):
    NoSeq = 0
    PositiveSeq = 0b0001
    NegativeSeq = 0b0011
    WithEvent = 0b0100


class Serialization(IntEnum):
    Raw = 0
    JSON = 0b0001


class EventType(IntEnum):
    StartConnection = 1
    FinishConnection = 2
    ConnectionStarted = 50
    ConnectionFailed = 51
    ConnectionFinished = 52
    StartSession = 100
    CancelSession = 101
    FinishSession = 102
    SessionStarted = 150
    SessionCanceled = 151
    SessionFinished = 152
    SessionFailed = 153
    UsageResponse = 154
    TaskRequest = 200
    TTSSentenceStart = 350
    TTSSentenceEnd = 351
    TTSResponse = 352
    TTSSubtitle = 364


@dataclass
class Message:
    type: MsgType
    flag: MsgFlag = MsgFlag.NoSeq
    serialization: Serialization = Serialization.JSON
    event: EventType | int | None = None
    session_id: str = ""
    connect_id: str = ""
    sequence: int = 0
    error_code: int = 0
    payload: bytes = b""

    def marshal(self) -> bytes:
        header = bytes(
            [
                0x11,
                (int(self.type) << 4) | int(self.flag),
                (int(self.serialization) << 4),
                0x00,
            ]
        )
        chunks = [header]
        if self.flag == MsgFlag.WithEvent:
            chunks.append(struct.pack(">i", int(self.event or 0)))
            if self.event not in {
                EventType.StartConnection,
                EventType.FinishConnection,
                EventType.ConnectionStarted,
                EventType.ConnectionFailed,
            }:
                sid = self.session_id.encode("utf-8")
                chunks.append(struct.pack(">I", len(sid)))
                chunks.append(sid)
        if self.flag in {MsgFlag.PositiveSeq, MsgFlag.NegativeSeq}:
            chunks.append(struct.pack(">i", self.sequence))
        chunks.append(struct.pack(">I", len(self.payload)))
        chunks.append(self.payload)
        return b"".join(chunks)

    @classmethod
    def from_bytes(cls, data: bytes) -> "Message":
        if len(data) < 8:
            raise ValueError(f"Response frame too short: {len(data)} bytes")
        msg_type = MsgType(data[1] >> 4)
        flag = MsgFlag(data[1] & 0x0F)
        serialization = Serialization(data[2] >> 4)
        offset = (data[0] & 0x0F) * 4
        msg = cls(type=msg_type, flag=flag, serialization=serialization)
        if msg_type == MsgType.Error:
            msg.error_code = struct.unpack(">I", data[offset : offset + 4])[0]
            offset += 4
        if flag == MsgFlag.WithEvent:
            event_value = struct.unpack(">i", data[offset : offset + 4])[0]
            try:
                msg.event = EventType(event_value)
            except ValueError:
                msg.event = event_value
            offset += 4
            if msg.event not in {
                EventType.ConnectionStarted,
                EventType.ConnectionFailed,
                EventType.ConnectionFinished,
            }:
                sid_len = struct.unpack(">I", data[offset : offset + 4])[0]
                offset += 4
                msg.session_id = data[offset : offset + sid_len].decode("utf-8")
                offset += sid_len
            if msg.event in {
                EventType.ConnectionStarted,
                EventType.ConnectionFailed,
                EventType.ConnectionFinished,
            }:
                conn_len = struct.unpack(">I", data[offset : offset + 4])[0]
                offset += 4
                msg.connect_id = data[offset : offset + conn_len].decode("utf-8")
                offset += conn_len
        if flag in {MsgFlag.PositiveSeq, MsgFlag.NegativeSeq}:
            msg.sequence = struct.unpack(">i", data[offset : offset + 4])[0]
            offset += 4
        payload_len = struct.unpack(">I", data[offset : offset + 4])[0]
        offset += 4
        msg.payload = data[offset : offset + payload_len]
        return msg

    def payload_text(self) -> str:
        return self.payload.decode("utf-8", "replace")


def make_event_message(event: EventType, session_id: str = "", payload: bytes = b"{}") -> Message:
    return Message(
        type=MsgType.FullClientRequest,
        flag=MsgFlag.WithEvent,
        serialization=Serialization.JSON,
        event=event,
        session_id=session_id,
        payload=payload,
    )


async def receive_message(websocket) -> Message:
    data = await websocket.recv()
    if not isinstance(data, bytes):
        raise RuntimeError(f"Unexpected text WebSocket message: {data}")
    return Message.from_bytes(data)


async def wait_for_event(websocket, event: EventType) -> Message:
    msg = await receive_message(websocket)
    if msg.type == MsgType.Error:
        raise RuntimeError(f"Server error {msg.error_code}: {msg.payload_text()}")
    if msg.event != event:
        raise RuntimeError(f"Expected event {event.name}, got {msg.event}: {msg.payload_text()}")
    return msg


def load_turns(path: Path) -> list[dict[str, str]]:
    turns = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(turns, list) or not turns:
        raise SystemExit("--nlp-texts must be a non-empty JSON list")
    normalized: list[dict[str, str]] = []
    for i, turn in enumerate(turns, 1):
        if not isinstance(turn, dict):
            raise SystemExit(f"Turn {i} must be an object")
        speaker = str(turn.get("speaker", "")).strip()
        text = str(turn.get("text", "")).strip()
        if not speaker or not text:
            raise SystemExit(f"Turn {i} requires non-empty speaker and text")
        if len(text) > 300:
            raise SystemExit(f"Turn {i} exceeds 300 characters")
        normalized.append({"speaker": speaker, "text": text})
    return normalized


def build_tts_payload(turn: dict[str, str], args: argparse.Namespace, request_id: str, turn_index: int) -> dict:
    return {
        "user": {"uid": args.uid},
        "event": int(EventType.TaskRequest),
        "namespace": "BidirectionalTTS",
        "req_params": {
            "speaker": turn["speaker"],
            "text": turn["text"],
            "audio_params": {
                "format": args.format,
                "sample_rate": args.sample_rate,
                "speech_rate": args.speech_rate,
                "pitch": args.pitch,
                "loudness_rate": args.loudness_rate,
            },
            "additions": json.dumps(
                {
                    "explicit_language": args.explicit_language,
                    "disable_markdown_filter": True,
                    "aigc_watermark": False,
                },
                ensure_ascii=False,
            ),
        },
        "request": {
            "reqid": f"{request_id}-{turn_index:03d}",
            "operation": "submit",
        },
    }


def build_start_session_payload(args: argparse.Namespace, speaker: str) -> dict:
    return {
        "event": int(EventType.StartSession),
        "namespace": "BidirectionalTTS",
        "user": {"uid": args.uid},
        "req_params": {
            "speaker": speaker,
            "audio_params": {
                "format": args.format,
                "sample_rate": args.sample_rate,
                "speech_rate": args.speech_rate,
                "pitch": args.pitch,
                "loudness_rate": args.loudness_rate,
            },
        },
    }


async def synthesize_turn(websockets, args: argparse.Namespace, headers: dict[str, str], turn: dict[str, str], req_id: str, turn_index: int, log_event) -> tuple[list[bytes], dict[str, str]]:
    session_id = str(uuid.uuid4())
    audio_chunks: list[bytes] = []
    response_headers: dict[str, str] = {}

    async with websockets.connect(args.endpoint, additional_headers=headers, open_timeout=args.timeout) as ws:
        response = getattr(ws, "response", None)
        response_headers = dict(getattr(response, "headers", {}) or {})
        log_event(
            {
                "event": "ConnectionOpened",
                "turn": turn_index,
                "speaker": turn["speaker"],
                "response_headers": response_headers,
            }
        )

        await ws.send(make_event_message(EventType.StartConnection).marshal())
        await wait_for_event(ws, EventType.ConnectionStarted)

        start_payload = json.dumps(build_start_session_payload(args, turn["speaker"]), ensure_ascii=False).encode("utf-8")
        log_event({"event": "StartSession", "turn": turn_index, "speaker": turn["speaker"]})
        await ws.send(make_event_message(EventType.StartSession, session_id=session_id, payload=start_payload).marshal())
        await wait_for_event(ws, EventType.SessionStarted)

        payload = build_tts_payload(turn, args, req_id, turn_index)
        log_event({"event": "TaskRequest", "turn": turn_index, "speaker": turn["speaker"], "text": turn["text"]})
        await ws.send(
            make_event_message(
                EventType.TaskRequest,
                session_id=session_id,
                payload=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            ).marshal()
        )

        turn_had_audio = False
        session_finished = False
        while True:
            try:
                msg = await asyncio.wait_for(receive_message(ws), timeout=args.turn_idle_timeout)
            except asyncio.TimeoutError:
                if turn_had_audio:
                    log_event({"event": "TurnIdleTimeout", "turn": turn_index, "seconds": args.turn_idle_timeout})
                    break
                raise RuntimeError(f"No audio returned for turn {turn_index} before idle timeout")
            if msg.type == MsgType.Error:
                log_event({"type": "error", "turn": turn_index, "error_code": msg.error_code, "payload": msg.payload_text()})
                raise RuntimeError(f"Server error {msg.error_code}: {msg.payload_text()}")
            event_name = msg.event.name if isinstance(msg.event, EventType) else str(msg.event)
            if msg.type == MsgType.AudioOnlyServer and msg.event == EventType.TTSResponse:
                turn_had_audio = True
                audio_chunks.append(msg.payload)
                log_event({"event": event_name, "turn": turn_index, "speaker": turn["speaker"], "audio_bytes": len(msg.payload)})
                continue
            if msg.type == MsgType.FullServerResponse:
                payload_text = msg.payload_text()
                try:
                    event_payload = json.loads(payload_text) if payload_text else {}
                except json.JSONDecodeError:
                    event_payload = {"raw": payload_text}
                log_event({"event": event_name, "turn": turn_index, "speaker": turn["speaker"], "payload": event_payload})
                if msg.event == EventType.SessionFailed:
                    raise RuntimeError(f"Session failed: {event_payload}")
                if msg.event == EventType.TTSSentenceEnd:
                    break
                if msg.event == EventType.SessionFinished:
                    session_finished = True
                    break

        if not session_finished:
            await ws.send(make_event_message(EventType.FinishSession, session_id=session_id).marshal())
            while True:
                msg = await receive_message(ws)
                if msg.type == MsgType.Error:
                    log_event({"type": "error", "turn": turn_index, "error_code": msg.error_code, "payload": msg.payload_text()})
                    raise RuntimeError(f"Server error {msg.error_code}: {msg.payload_text()}")
                event_name = msg.event.name if isinstance(msg.event, EventType) else str(msg.event)
                payload_text = msg.payload_text()
                try:
                    event_payload = json.loads(payload_text) if payload_text else {}
                except json.JSONDecodeError:
                    event_payload = {"raw": payload_text}
                log_event({"event": event_name, "turn": turn_index, "speaker": turn["speaker"], "payload": event_payload})
                if msg.event == EventType.SessionFinished:
                    break

        await ws.send(make_event_message(EventType.FinishConnection).marshal())
        await wait_for_event(ws, EventType.ConnectionFinished)

    return audio_chunks, response_headers


async def generate(args: argparse.Namespace) -> None:
    try:
        import websockets
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "websockets is required. Run with: "
            "uv run --with websockets python scripts/generate_volcengine_bidirectional_tts.py ..."
        ) from exc

    api_key = os.getenv("VOLCENGINE_TTS_API_KEY")
    resource_id = os.getenv("VOLCENGINE_TTS_RESOURCE_ID", DEFAULT_RESOURCE_ID)
    if not api_key:
        raise SystemExit("Set VOLCENGINE_TTS_API_KEY first.")

    turns = load_turns(args.nlp_texts)
    req_id = str(uuid.uuid4())
    base_headers = {
        "X-Api-Key": api_key,
        "X-Api-Resource-Id": resource_id,
    }
    if args.return_usage:
        base_headers["X-Control-Require-Usage-Tokens-Return"] = "*"

    args.out.parent.mkdir(parents=True, exist_ok=True)
    log_path = args.out.with_suffix(args.out.suffix + ".responses.jsonl")
    text_path = args.out.with_suffix(args.out.suffix + ".texts.json")
    audio_chunks: list[bytes] = []
    response_headers_by_turn: list[dict[str, str]] = []

    with log_path.open("w", encoding="utf-8") as log:
        def log_event(obj: dict) -> None:
            log.write(json.dumps(obj, ensure_ascii=False) + "\n")
            log.flush()

        for turn_index, turn in enumerate(turns, 1):
            headers = dict(base_headers)
            headers["X-Api-Connect-Id"] = f"{req_id}-{turn_index:03d}"
            chunks, response_headers = await synthesize_turn(websockets, args, headers, turn, req_id, turn_index, log_event)
            audio_chunks.extend(chunks)
            response_headers_by_turn.append(response_headers)

    if not audio_chunks:
        raise SystemExit(f"No audio bytes returned. Inspect response log: {log_path}")
    args.out.write_bytes(b"".join(audio_chunks))
    text_path.write_text(json.dumps(turns, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.out)
    print(log_path)
    print(text_path)
    logids = [headers.get("X-Tt-Logid") for headers in response_headers_by_turn if headers.get("X-Tt-Logid")]
    if logids:
        print(f"X-Tt-Logid: {','.join(logids)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--nlp-texts", required=True, type=Path, help="Audited dialogue JSON list")
    parser.add_argument("--out", required=True, type=Path, help="Output audio path, e.g. podcast.mp3")
    parser.add_argument("--endpoint", default=os.getenv("VOLCENGINE_TTS_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--format", default="mp3", choices=["mp3", "pcm", "ogg_opus", "wav"])
    parser.add_argument("--sample-rate", type=int, default=24000)
    parser.add_argument("--speech-rate", type=int, default=0)
    parser.add_argument("--pitch", type=int, default=0)
    parser.add_argument("--loudness-rate", type=int, default=0)
    parser.add_argument("--explicit-language", default="zh-cn")
    parser.add_argument("--voice-1", default=os.getenv("VOLCENGINE_TTS_VOICE_1", DEFAULT_VOICE_1))
    parser.add_argument("--voice-2", default=os.getenv("VOLCENGINE_TTS_VOICE_2", DEFAULT_VOICE_2))
    parser.add_argument("--uid", default=os.getenv("VOLCENGINE_TTS_UID", "codex-notebooklm"))
    parser.add_argument("--return-usage", action="store_true", default=False)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--turn-idle-timeout", type=float, default=5.0)
    args = parser.parse_args()
    asyncio.run(generate(args))


if __name__ == "__main__":
    main()
