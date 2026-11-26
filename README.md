# a2-real-world-messy-text
A messy text input from the command line, uses Gemini to extract structured data, validates it against a Pydantic schema, and prints clean JSON. If the AI's output fails validation, your code must automatically retry (up to 3 times) by feeding the validation error back to the model so it can fix its mistake
