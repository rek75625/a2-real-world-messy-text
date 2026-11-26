import sys
from pathlib import Path
from google import genai
from schema import Extracted
from google.genai import types
from dotenv import load_dotenv
from pydantic import ValidationError

# Load GEMINI_API_KEY from .env
load_dotenv()

def main():
    # 1. Check command-line argument
    if len(sys.argv) < 2:
        print("Usage: uv run extract.py \"<messy text>\"", file=sys.stderr)
        sys.exit(1)

    messy_text = sys.argv[1]

    # 2. Load prompt from file
    prompt_path = Path("prompts/extract.txt")
    if not prompt_path.exists():
        print("Error: prompts/extract.txt not found.", file=sys.stderr)
        sys.exit(1)
    system_prompt = prompt_path.read_text(encoding="utf-8")

    # 3. Initialize Gemini client
    client = genai.Client()
    
    # Build conversation history so we can append errors on retry
    messages = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=f"Extract data from this text:\n\n{messy_text}")]
        )
    ]

    max_attempts = 3

    for attempt in range(1, max_attempts + 1):
        try:
            print(f"Attempt {attempt} of {max_attempts}...", file=sys.stderr)
            
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=messages,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=Extracted,
                    temperature=0.1,
                ),
            )

            raw_json = response.text
            
            # 4. Validate against Pydantic schema
            validated_data = Extracted.model_validate_json(raw_json)

            # 5. Print ONLY clean JSON to stdout and exit
            print(validated_data.model_dump_json(indent=2))
            sys.exit(0)

        except ValidationError as e:
            print(f"Validation failed on attempt {attempt}: {e}", file=sys.stderr)
            
            # Append the model's invalid reply and the exact Pydantic error for the next attempt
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
            print(f"API or runtime error on attempt {attempt}: {e}", file=sys.stderr)

    print("Failed to extract valid JSON after 3 attempts.", file=sys.stderr)
    sys.exit(1)

if __name__ == "__main__":
    main()
