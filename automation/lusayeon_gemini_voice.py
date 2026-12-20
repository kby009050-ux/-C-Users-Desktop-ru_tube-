"""루사연 voice production: Google Gemini official API only.
Uses existing GitHub Actions secret; never prints the key or full response.
Stores one WAV per utterance; failed units are listed and successful units retained.
"""
import base64, hashlib, json, os, sys, time, wave
from pathlib import Path
from google import genai
from google.genai import errors

VOICE_SET = {"Kore","Orus","Sulafat","Algenib","Gacrux","Umbriel","Charon"}
MODEL = "gemini-3.8-flash-tts"
key = os.environ.get("GEMINI_API_KEY")
if not key:
    raise SystemExit("GEMINI_API_KEY secret is not configured.")
request = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
units = request["units"]
only = set(request.get("only_ids", []))
out = Path("automation/gemini_voice_output")
out.mkdir(parents=True, exist_ok=True)
metadata = []
errors_list = []
client = genai.Client(api_key=key, http_options={"api_version":"v1beta"})
try:
    for unit in units:
        n = unit["id"]
        if only and n not in only:
            continue
        voice = unit["voice"]
        if voice not in VOICE_SET:
            raise ValueError("Unsupported role voice")
        for attempt in range(3):
            try:
                # Separate style annotation so directing notes are not spoken.
                interaction = client.interactions.create(
                    model=MODEL,
                    input=[{"type":"user_input","content":[{
                        "type":"text","text":unit["text"],
                        "annotations":[{"type":"speech_metadata","style":unit["style"]}]
                    }]}],
                    response_format={"type":"audio"},
                    generation_config={"speech_config":[{"voice":voice}]},
                )
                result = interaction.output_audio
                if not result or not result.data:
                    raise RuntimeError("empty audio output")
                data = base64.b64decode(result.data)
                if data[:4] != b"RIFF":
                    raise RuntimeError("expected WAV output from Gemini")
                target = out / f"voice_{n:02d}.wav"
                target.write_bytes(data)
                with wave.open(str(target), "rb") as f:
                    duration = f.getnframes() / f.getframerate()
                    if not (0.25 <= duration <= 65):
                        raise RuntimeError("invalid audio duration")
                    if not any(f.readframes(f.getnframes())):
                        raise RuntimeError("empty PCM")
                metadata.append({"id":n, "scene":unit["scene"],"voice":voice,
                    "text":unit["text"],"seconds":duration,"file":target.name,
                    "sha256":hashlib.sha256(data).hexdigest(),"model":MODEL})
                print(f"OK unit {n:02d}, {voice}, {duration:.2f}s",flush=True)
                break
            except Exception as exc:
                code = getattr(exc, "code", None)
                transient = code in (408, 429, 500, 502, 503, 504)
                if transient and attempt < 2:
                    wait = 20 * (attempt + 1)
                    print(f"Temporary API error {code}: retrying unit {n} in {wait}s",flush=True)
                    time.sleep(wait)
                    continue
                # Print only error type and code: never print request headers or key.
                errors_list.append({"id":n,"code":code,"type":type(exc).__name__})
                print(f"FAILED unit {n}: {type(exc).__name__} / {code}",flush=True)
                # Stop on authentication, model access or malformed request, to avoid repeat charges.
                if code in (400,401,403,404):
                    break
                break
        if errors_list and errors_list[-1].get("code") in (400,401,403,404):
            break
        time.sleep(7)
finally:
    client.close()
    (out/"manifest.json").write_text(json.dumps({"model":MODEL,"request":request["title"],"generated":metadata,"failed":errors_list},ensure_ascii=False,indent=2),encoding="utf-8")
if errors_list or len(metadata) != len([u for u in units if not only or u["id"] in only]):
    raise SystemExit("Incomplete: partial output retained. Retry only failed or missing IDs.")
