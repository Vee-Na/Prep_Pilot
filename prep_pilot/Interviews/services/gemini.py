import json
from django.conf import settings
from google import genai
from google.genai import types

_client = genai.Client(api_key=settings.GEMINI_API_KEY)

SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "text": {"type": "STRING", "description": "The interview question"},
            "ideal_answer": {"type": "STRING", "description": "A concise model answer"},
        },
        "required": ["text", "ideal_answer"],
    },
}


def generate_questions(interview_type, difficulty, num_questions, topic=None, avoid=()):
    prompt = f"Generate {num_questions} {difficulty} {interview_type} interview questions"
    if topic:
        prompt += f" about {topic}"
    prompt += "."
    if avoid:
        prompt += "\nDo not repeat or rephrase any of these:\n" + "\n".join(
            f"- {q}" for q in avoid
        )

    resp = _client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=SCHEMA,
            temperature=0.8,
        ),
    )
    return json.loads(resp.text)