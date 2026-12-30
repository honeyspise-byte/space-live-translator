import argparse
import asyncio
import json
import logging
import os
from contextlib import suppress
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from google import genai
from google.genai import types
import uvicorn

APP_NAME = "スペース同時通訳リスナー"
APP_VERSION = "1.2"
MODEL_NAME = "gemini-4-live-translate"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
SILENCE_100MS_PCM16K = b"\x00" * 3200
ALLOWED_VOICES = {
    "Fola",
    "Zephyr",
    "Aoede",
    "Kore",
    "Puck",
    "Charon",
    "replicate",
}
VOICE_LIST = ["Fola", "Zephyr", "Aoede", "Kore", "Puck", "Charon", "replicate"]
ALLOWED_ROLES = {"listen", "speak"}
SUPPORTED_TARGETS = {
    "ja": "Japanese",
    "en": "English",
    "ko": "Korean",
    "zh": "Mandarin Chinese",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
}

BASE_DIR = Path(__file__).resolve().parent
INDEX_HTML = BASE_DIR / "static" / "index.html"
DOTENV_PATH = BASE_DIR / ".env"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("space_live_translator")


def _load_dotenv_if_needed(env_path: Path = DOTENV_PATH) -> None:
    if not env_path.is_file():
        return
    try:
        raw_text = env_path.read_text(encoding="utf-8")
    except OSError:
        return
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        os.environ.setdefault(key, val)


_load_dotenv_if_needed()

app = FastAPI(title=APP_NAME, version=APP_VERSION)


def _is_leading_tiny_zero_pcm(chunk: bytes) -> bool:
    if not chunk:
        return True
    if len(chunk) <= 4 and all(b == 0 for b in chunk):
        return True
    return False


def _build_live_config(
    target: str,
    voice: str,
    echo: str,
    role: str = "listen",
) -> types.LiveConnectConfig:
    speech_config = None
    if voice != "replicate":
        speech_config = types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
            )
        )

    system_instruction = None
    if target == "ja":
        system_instruction = (
            "Translate spoken audio accurately and naturally into clear, "
            "easy-to-follow spoken Japanese. Keep proper nouns and technical terms natural."
        )
    elif target in SUPPORTED_TARGETS:
        lang_name = SUPPORTED_TARGETS[target]
        system_instruction = (
            f"Translate spoken audio accurately and naturally into clear, conversational spoken "
            f"{lang_name} suitable for a live audio space. Keep proper nouns and technical terms natural."
        )

    kwargs = {
        "response_modalities": [types.Modality.AUDIO],
        "translation_config": types.TranslationConfig(
            target_language_code=target,
            echo_target_language=(echo == "1"),
        ),
        "input_audio_transcription": types.AudioTranscriptionConfig(),
        "output_audio_transcription": types.AudioTranscriptionConfig(),
    }
    if speech_config is not None:
        kwargs["speech_config"] = speech_config
    if system_instruction is not None:
        kwargs["system_instruction"] = system_instruction

    return types.LiveConnectConfig(**kwargs)


def _sanitize_error_message(exc: Exception) -> str:
    msg = str(exc)
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if api_key and api_key in msg:
        msg = msg.replace(api_key, "[REDACTED]")
    lower = msg.lower()
    if "429" in msg or "resource_exhausted" in lower or "quota" in lower:
        return "APIの利用上限に達しています。少し時間をおいてから再試行してください。"
    if "401" in msg or "403" in msg or "api key" in lower or "permission" in lower:
        return "APIキーの認証に失敗しました。GEMINI_API_KEYの設定を確認してください。"
    return f"通訳接続でエラーが発生しました: {msg[:180]}"


def _run_self_test() -> int:
    assert INDEX_HTML.is_file(), f"Missing UI file: {INDEX_HTML}"
    cfg_ja = _build_live_config("ja", "Fola", "0", "listen")
    cfg_en = _build_live_config("en", "replicate", "1", "speak")
    cfg_en_zephyr = _build_live_config("en", "Zephyr", "0", "speak")
    cfg_ja_charon = _build_live_config("ja", "Charon", "0", "listen")
    cfg_ko_rep = _build_live_config("ko", "replicate", "0", "speak")
    assert cfg_ja.translation_config.target_language_code == "ja"
    assert cfg_ja.speech_config is not None
    assert cfg_en.translation_config.target_language_code == "en"
    assert cfg_en.speech_config is None
    assert "English" in (cfg_en_zephyr.system_instruction or "")
    assert cfg_en_zephyr.speech_config is not None
    assert cfg_ja_charon.speech_config is not None
    assert "Korean" in (cfg_ko_rep.system_instruction or "")
    assert cfg_ko_rep.speech_config is None
    route_paths = {getattr(r, "path", "") for r in app.routes}
    for required in ("/", "/api/health", "/ws"):
        assert required in route_paths, f"Missing route: {required}"
    print("SELF_TEST_OK")
    return 0


async def _safe_send_json(websocket: WebSocket, payload: dict) -> bool:
    try:
        await websocket.send_json(payload)
        return True
    except Exception:
        return False


@app.get("/")
async def index():
    return FileResponse(
        INDEX_HTML,
        media_type="text/html; charset=utf-8",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/health")
async def health():
    return JSONResponse(
        {
            "ok": True,
            "app": APP_NAME,
            "version": APP_VERSION,
            "model": MODEL_NAME,
            "targets": list(SUPPORTED_TARGETS.keys()),
            "voices": VOICE_LIST,
            "api_key_ready": bool(os.environ.get("GEMINI_API_KEY")),
        },
        headers={"Cache-Control": "no-store"},
    )


@app.websocket("/ws")
async def websocket_bridge(websocket: WebSocket):
    await websocket.accept()

    target = (websocket.query_params.get("target") or "ja").strip()[:12] or "ja"
    voice_raw = (websocket.query_params.get("voice") or "Fola").strip()
    voice = voice_raw if voice_raw in ALLOWED_VOICES else "Fola"
    echo = "1" if websocket.query_params.get("echo") == "1" else "0"
    role_raw = (websocket.query_params.get("role") or "listen").strip().lower()
    role = role_raw if role_raw in ALLOWED_ROLES else "listen"

    if not os.environ.get("GEMINI_API_KEY"):
        await _safe_send_json(
            websocket,
            {
                "type": "error",
                "message": "環境変数 GEMINI_API_KEY が見つかりません。",
            },
        )
        await websocket.close(code=1011)
        return

    client = genai.Client(http_options={"api_version": "v1beta"})
    config = _build_live_config(target=target, voice=voice, echo=echo, role=role)

    audio_queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=80)
    client_alive = True
    stop_event = asyncio.Event()
    flush_event = asyncio.Event()

    async def client_reader():
        nonlocal client_alive
        try:
            while client_alive:
                message = await websocket.receive()
                if message.get("type") == "websocket.disconnect":
                    break
                data = message.get("bytes")
                if data:
                    if audio_queue.full():
                        with suppress(asyncio.QueueEmpty):
                            audio_queue.get_nowait()
                    with suppress(asyncio.QueueFull):
                        audio_queue.put_nowait(data)
                    continue
                text = message.get("text")
                if text:
                    with suppress(json.JSONDecodeError):
                        ctrl = json.loads(text)
                        ctrl_type = str(ctrl.get("type", "")).strip().lower()
                        if ctrl_type == "flush":
                            flush_event.set()
                        elif ctrl_type == "stop":
                            break
        except WebSocketDisconnect:
            pass
        except Exception as exc:
            logger.debug("client_reader ended: %s", _sanitize_error_message(exc))
        finally:
            client_alive = False
            stop_event.set()

    reader_task = asyncio.create_task(client_reader())
    reconnect_count = 0
    max_error_retries = 3

    try:
        while client_alive:
            rotate_session = False
            sent_audio_in_session = False
            logger.info(
                "Connecting Live Translate session (role=%s, target=%s, voice=%s, echo=%s)",
                role,
                target,
                voice,
                echo,
            )
            try:
                async with client.aio.live.connect(model=MODEL_NAME, config=config) as session:
                    reconnect_count = 0
                    if role == "speak":
                        status_msg = f"話す通訳スタンバイ完了（日本語 → {target.upper()}）"
                    elif target == "ja":
                        status_msg = "同時通訳中（70言語以上自動判別 → 日本語）"
                    else:
                        status_msg = f"同時通訳中（自動判別 → {target}）"

                    if not await _safe_send_json(
                        websocket,
                        {"type": "status", "state": "listening", "role": role, "message": status_msg},
                    ):
                        break

                    async def upstream_sender():
                        while client_alive and not rotate_session and not stop_event.is_set():
                            if flush_event.is_set():
                                flush_event.clear()
                                await session.send_realtime_input(audio_stream_end=True)
                                continue
                            try:
                                chunk = await asyncio.wait_for(audio_queue.get(), timeout=40.0)
                            except asyncio.TimeoutError:
                                chunk = SILENCE_100MS_PCM16K
                            await session.send_realtime_input(
                                audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000")
                            )

                    async def upstream_receiver():
                        nonlocal rotate_session, sent_audio_in_session
                        while client_alive and not rotate_session and not stop_event.is_set():
                            async for msg in session.receive():
                                if not client_alive or stop_event.is_set():
                                    return
                                if msg.go_away:
                                    await _safe_send_json(
                                        websocket,
                                        {
                                            "type": "status",
                                            "state": "reconnecting",
                                            "role": role,
                                            "message": "連続60分枠の自動つなぎ直し中...",
                                        },
                                    )
                                    rotate_session = True
                                    return
                                um = getattr(msg, "usage_metadata", None)
                                if um is not None:
                                    p_tok = int(getattr(um, "prompt_token_count", 0) or 0)
                                    r_tok = int(getattr(um, "response_token_count", 0) or 0)
                                    t_tok = int(getattr(um, "total_token_count", 0) or (p_tok + r_tok))
                                    if t_tok > 0:
                                        await _safe_send_json(
                                            websocket,
                                            {
                                                "type": "usage",
                                                "prompt_tokens": p_tok,
                                                "response_tokens": r_tok,
                                                "total_tokens": t_tok,
                                            },
                                        )
                                sc = msg.server_content
                                if not sc:
                                    continue
                                if sc.input_transcription and sc.input_transcription.text:
                                    await _safe_send_json(
                                        websocket,
                                        {
                                            "type": "input_transcript",
                                            "text": sc.input_transcription.text,
                                            "lang": getattr(sc.input_transcription, "language_code", "") or "",
                                        },
                                    )
                                if sc.output_transcription and sc.output_transcription.text:
                                    await _safe_send_json(
                                        websocket,
                                        {
                                            "type": "output_transcript",
                                            "text": sc.output_transcription.text,
                                        },
                                    )
                                if sc.model_turn:
                                    for part in (sc.model_turn.parts or []):
                                        if part.inline_data and part.inline_data.data:
                                            audio_bytes = part.inline_data.data
                                            if not sent_audio_in_session and _is_leading_tiny_zero_pcm(audio_bytes):
                                                continue
                                            sent_audio_in_session = True
                                            try:
                                                await websocket.send_bytes(audio_bytes)
                                            except Exception:
                                                return
                                if sc.turn_complete:
                                    await _safe_send_json(websocket, {"type": "turn_complete"})
                            await asyncio.sleep(0)

                    sender_task = asyncio.create_task(upstream_sender())
                    receiver_task = asyncio.create_task(upstream_receiver())
                    stopper_task = asyncio.create_task(stop_event.wait())

                    done, pending = await asyncio.wait(
                        {sender_task, receiver_task, stopper_task},
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    for task in pending:
                        task.cancel()
                        with suppress(asyncio.CancelledError):
                            await task
                    for task in done:
                        if task is not stopper_task:
                            exc = task.exception()
                            if exc is not None and not isinstance(exc, asyncio.CancelledError):
                                raise exc

                    if not client_alive or stop_event.is_set():
                        break
                    if rotate_session:
                        continue
            except asyncio.CancelledError:
                break
            except Exception as exc:
                if not client_alive or stop_event.is_set():
                    break
                safe_msg = _sanitize_error_message(exc)
                logger.warning("Live Translate session error (role=%s): %s", role, safe_msg)
                reconnect_count += 1
                if reconnect_count > max_error_retries or "APIキー" in safe_msg or "上限" in safe_msg:
                    await _safe_send_json(websocket, {"type": "error", "message": safe_msg})
                    break
                await _safe_send_json(
                    websocket,
                    {
                        "type": "status",
                        "state": "reconnecting",
                        "role": role,
                        "message": f"接続を再試行しています... ({reconnect_count}/{max_error_retries})",
                    },
                )
                await asyncio.sleep(1.0)
    finally:
        client_alive = False
        stop_event.set()
        reader_task.cancel()
        with suppress(asyncio.CancelledError):
            await reader_task
        with suppress(Exception):
            await websocket.close()
        logger.info("WebSocket session closed (role=%s)", role)


def main() -> int:
    parser = argparse.ArgumentParser(description="Space Live Translator local server")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Bind host (default: 127.0.0.1)")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", str(DEFAULT_PORT))),
        help="Bind port (default: PORT env or 8765)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run offline checks without needing GEMINI_API_KEY",
    )
    args = parser.parse_args()

    if args.self_test:
        return _run_self_test()

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
