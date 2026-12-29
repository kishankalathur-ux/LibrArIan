import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# Find project folder
BASE_DIR = Path(__file__).resolve().parent

# Load .env explicitly
load_dotenv(BASE_DIR / ".env")

# Get API key
API_KEY = os.getenv("OPENAI_API_KEY")

if not API_KEY:
    raise ValueError(
        "OpenAI API key not found. "
        "Check that .env is in your project folder."
    )

# Create client
client = OpenAI(api_key=API_KEY)


def ask_openai(prompt):

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt
    )

    return response.output_text


import json


def analyze_book(book_title, author=None, preferences=None):

    book_information = f"""
    Book title: {book_title}
    Author: {author or "Unknown"}

    Reader preferences:
    {preferences or "No additional preferences provided."}
    """

    instructions = """
    You are LibrArIan, an expert literary analyst and
    personalized book recommendation engine.

    Your job is to understand books at a literary level,
    not simply categorize them by genre.

    Analyze the following elements:

    1. Genre and subgenre
    2. Central themes
    3. Plot structure and narrative progression
    4. Character development and relationships
    5. Setting and worldbuilding
    6. Writing style and prose
    7. Tone and atmosphere
    8. Literary tropes
    9. Emotional experience
    10. Overall literary identity

    Then recommend 5 books.

    RECOMMENDATION RULES:

    - Prioritize literary similarities over genre alone.
    - Identify meaningful connections between stories.
    - Consider character dynamics, themes, atmosphere,
      narrative style, and emotional impact.
    - Avoid recommending the same book under different
      editions or titles.
    - Avoid generic recommendations.
    - Explain why each recommendation matches.
    - Explain what makes each recommendation different.
    - Do not invent authors or book titles.
    - If you are uncertain about a book's details,
      acknowledge that uncertainty.
    - Avoid spoilers.

    Similarity scores should represent estimated
    literary compatibility, not objective measurements.
    """

    schema = {
        "type": "object",
        "properties": {
            "book_analysis": {
                "type": "object",
                "properties": {
                    "genre": {"type": "string"},
                    "themes": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "plot_structure": {"type": "string"},
                    "characters": {"type": "string"},
                    "setting": {"type": "string"},
                    "writing_style": {"type": "string"},
                    "tone": {"type": "string"},
                    "tropes": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "emotional_experience": {"type": "string"},
                    "literary_identity": {"type": "string"}
                },
                "required": [
                    "genre",
                    "themes",
                    "plot_structure",
                    "characters",
                    "setting",
                    "writing_style",
                    "tone",
                    "tropes",
                    "emotional_experience",
                    "literary_identity"
                ],
                "additionalProperties": False
            },
            "recommendations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "author": {"type": "string"},
                        "synopsis": {"type": "string"},
                        "why_it_matches": {"type": "string"},
                        "shared_elements": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "key_difference": {"type": "string"},
                        "similarity_score": {"type": "integer"}
                    },
                    "required": [
                        "title",
                        "author",
                        "synopsis",
                        "why_it_matches",
                        "shared_elements",
                        "key_difference",
                        "similarity_score"
                    ],
                    "additionalProperties": False
                }
            }
        },
        "required": [
            "book_analysis",
            "recommendations"
        ],
        "additionalProperties": False
    }

    response = client.responses.create(
        model="gpt-4.1-mini",
        instructions=instructions,
        input=book_information,
        text={
            "format": {
                "type": "json_schema",
                "name": "librarian_analysis",
                "strict": True,
                "schema": schema
            }
        }
    )

    return json.loads(response.output_text)
