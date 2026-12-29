
import json
from openai_client import client
from database import get_reader_ratings


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MODEL = "gpt-4.1-mini"
RECOMMENDATION_COUNT = 5


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def parse_profile(profile):
    """Convert a stored StoryProfile into a dictionary."""

    if not profile:
        return {}

    if isinstance(profile, dict):
        return profile

    try:
        return json.loads(profile)
    except (TypeError, json.JSONDecodeError):
        return {}


def prepare_book(book):
    """Prepare a book and its literary profile for AI analysis."""

    return {
        "title": book.get("title", "Unknown"),
        "author": book.get("author") or "Unknown",
        "rating": float(book.get("rating", 3)),
        "literary_profile": parse_profile(book.get("profile"))
    }


def prepare_preferences(preferences):
    """Convert reader preferences into a dictionary."""

    if not preferences:
        return {}

    if isinstance(preferences, dict):
        return preferences

    if hasattr(preferences, "model_dump"):
        return preferences.model_dump()

    return {}


# --------------------------------------------------
# LITERARY DNA AND RECOMMENDATION ENGINE
# --------------------------------------------------

def analyze_reading_history(
    reader_id,
    ratings=None,
    preferences=None
):
    """
    Analyze books rated positively and negatively.

    Generate Literary DNA and personalized recommendations.
    """

    # Retrieve the reader's actual library.
    if ratings is None:
        ratings = get_reader_ratings(reader_id)

    if not ratings:
        return {
            "liked_books": [],
            "disliked_books": [],
            "literary_dna": None,
            "reader_identity": "",
            "recommendation_strategy": "",
            "recommendations": [],
            "message": "Add and rate books to generate recommendations."
        }

    # Prepare the reading history.
    prepared_books = [
        prepare_book(book)
        for book in ratings
    ]

    # Separate positive, negative and neutral experiences.
    liked_books = [
        book for book in prepared_books
        if book["rating"] >= 4
    ]

    disliked_books = [
        book for book in prepared_books
        if book["rating"] <= 2
    ]

    neutral_books = [
        book for book in prepared_books
        if 2 < book["rating"] < 4
    ]

    reader_preferences = prepare_preferences(preferences)

    # Do not pretend that one poorly rated book establishes
    # a definite dislike.
    has_positive_history = len(liked_books) > 0
    has_negative_history = len(disliked_books) > 0

    # Create a list of titles that must not be recommended.
    already_read = [
        book["title"].strip().casefold()
        for book in prepared_books
    ]

    # Build the analysis input.
    reading_history = {
        "books_loved_or_liked": liked_books,
        "books_disliked": disliked_books,
        "neutral_books": neutral_books,
        "reader_preferences": reader_preferences
    }

    instructions = """
You are LibrArIan, an expert literary analyst and
personalized book recommendation engine.

Your responsibility is to understand the reader's
literary taste by analyzing their actual reading history.

IMPORTANT RATING INTERPRETATION:

5 stars = Strongly enjoyed.
4 stars = Enjoyed.
3 stars = Neutral.
2 stars = Disliked.
1 star = Strongly disliked.

ANALYSIS:

1. Analyze positive reading experiences.
2. Identify recurring literary characteristics
   in books the reader enjoyed.
3. Analyze negative reading experiences.
4. Identify recurring characteristics in books
   the reader disliked.
5. Compare positive and negative experiences.
6. Identify themes, genres, character types,
   writing styles, settings, pacing and story structures
   associated with each group.
7. Create an overall Literary DNA profile.

IMPORTANT:

Do not assume that every characteristic of a
poorly rated book is disliked.

Look for recurring patterns across multiple books.
Distinguish between confirmed patterns and tentative
observations.

Use the supplied literary profiles as evidence.
Do not invent story details missing from those profiles.

RECOMMENDATIONS:

Recommend exactly five books where possible.

Recommendations must:

- Match the reader's positive literary preferences.
- Avoid characteristics repeatedly associated with
  their disliked books.
- Consider genres, themes, characters, atmosphere,
  prose and narrative structure.
- Avoid books already present in the reading history.
- Avoid duplicate recommendations.
- Prefer published books with established authors.
- Never invent book titles or authors.
- Do not recommend a book merely because it shares
  the same genre.
- Explain specific literary connections.
- Avoid spoilers.

Similarity scores are estimated compatibility scores,
not objectively measured probabilities.

If the reading history is limited, acknowledge this
and avoid making overly confident conclusions.

Return valid JSON only.
"""

    schema = {
        "type": "object",
        "properties": {
            "reader_identity": {
                "type": "string"
            },
            "literary_dna": {
                "type": "object",
                "properties": {
                    "positive_traits": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "score": {"type": "integer"}
                            },
                            "required": ["name", "score"],
                            "additionalProperties": False
                        }
                    },
                    "negative_traits": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "score": {"type": "integer"}
                            },
                            "required": ["name", "score"],
                            "additionalProperties": False
                        }
                    },
                    "recommendation_strategy": {
                        "type": "string"
                    }
                },
                "required": [
                    "positive_traits",
                    "negative_traits",
                    "recommendation_strategy"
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
                        "score": {"type": "integer"},
                        "discovery_category": {"type": "string"},
                        "synopsis": {"type": "string"},
                        "reason": {"type": "string"},
                        "shared_themes": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "key_difference": {"type": "string"}
                    },
                    "required": [
                        "title",
                        "author",
                        "score",
                        "discovery_category",
                        "synopsis",
                        "reason",
                        "shared_themes",
                        "key_difference"
                    ],
                    "additionalProperties": False
                }
            }
        },
        "required": [
            "reader_identity",
            "literary_dna",
            "recommendations"
        ],
        "additionalProperties": False
    }

    # Send the reading history to OpenAI.
    response = client.responses.create(
        model=MODEL,
        instructions=instructions,
        input=json.dumps(reading_history, ensure_ascii=False),
        text={
            "format": {
                "type": "json_schema",
                "name": "librarian_reading_analysis",
                "strict": True,
                "schema": schema
            }
        }
    )

    try:
        result = json.loads(response.output_text)

    except (json.JSONDecodeError, TypeError):
        raise ValueError(
            "LibrArIan could not process the AI analysis."
        )

    # Validate and normalize Literary DNA.
    dna = result["literary_dna"]

    for group in ("positive_traits", "negative_traits"):
        for trait in dna[group]:
            trait["score"] = max(
                0,
                min(100, int(trait["score"]))
            )

    # Remove recommendations that are already in the library.
    filtered_recommendations = []

    seen_titles = set(already_read)

    for book in result["recommendations"]:

        normalized_title = book["title"].strip().casefold()

        if not normalized_title:
            continue

        if normalized_title in seen_titles:
            continue

        seen_titles.add(normalized_title)

        book["score"] = max(
            0,
            min(100, int(book["score"]))
        )

        filtered_recommendations.append(book)

    # Sort by estimated literary compatibility.
    filtered_recommendations.sort(
        key=lambda book: book["score"],
        reverse=True
    )

    filtered_recommendations = filtered_recommendations[
        :RECOMMENDATION_COUNT
    ]

    # Return everything required by recommendations.html.
    return {
        "liked_books": liked_books,
        "disliked_books": disliked_books,
        "literary_dna": dna,
        "reader_identity": result["reader_identity"],
        "recommendation_strategy": dna[
            "recommendation_strategy"
        ],
        "recommendations": filtered_recommendations,
        "neutral_books": neutral_books
    }


# --------------------------------------------------
# COMPATIBILITY FUNCTION
# --------------------------------------------------

def recommend_books(reader_id, ratings=None, preferences=None):
    """
    Compatibility wrapper for the existing main.py route.
    """

    result = analyze_reading_history(
        reader_id=reader_id,
        ratings=ratings,
        preferences=preferences
    )

    return result["recommendations"]
