import sys
import time
from pathlib import Path
from google import genai
from schema import Extracted
from google.genai import types
from dotenv import load_dotenv
from pydantic import ValidationError

load_dotenv()

def main():
    if len(sys.argv) < 2:
        print("Usage: uv run extract.py \"<messy text>\"", file=sys.stderr)
        sys.exit(1)

    messy_text = sys.argv[1]

    prompt_path = Path("prompts/extract.txt")
    if not prompt_path.exists():
        print("Error: prompts/extract.txt not found.", file=sys.stderr)
        sys.exit(1)
    system_prompt = prompt_path.read_text(encoding="utf-8")

    client = genai.Client()
    
    messages = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=f"Extract data from this text:\n\n{messy_text}")]
        )
    ]

    # Try primary model first, then fall back to less congested models on 503
    models_to_try = [
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
        "gemini-4-hydrogen",
    ]

    for attempt, model_name in enumerate(models_to_try, start=1):
        try:
            print(f"Attempt {attempt} using {model_name}...", file=sys.stderr)
            
            response = client.models.generate_content(
                model=model_name,
                contents=messages,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=Extracted,
                    temperature=0.1,
                ),
            )

            raw_json = response.text
            validated_data = Extracted.model_validate_json(raw_json)
            print(validated_data.model_dump_json(indent=2))
            sys.exit(0)

        except ValidationError as e:
            print(f"Validation failed on {model_name}: {e}", file=sys.stderr)
            messages.append(
                types.Content(role="model", parts=[types.Part.from_text(text=raw_json or "")])
            )
            messages.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(
                        text=f"Your previous JSON failed validation with this error:\n{e}\n\nPlease fix the JSON and try again."
                    )]
                )
            )
        except Exception as e:
            print(f"API error on {model_name}: {e}", file=sys.stderr)
            if attempt < len(models_to_try):
                time.sleep(2)  # Brief pause before switching models

    print("Failed to extract valid JSON across all fallback models.", file=sys.stderr)
    sys.exit(1)

if __name__ == "__main__":
    main()
