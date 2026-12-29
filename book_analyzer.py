from openai_client import client
from models import StoryProfile


def analyze_book(title, author=None):

    if not title or not title.strip():
        raise ValueError("Book title cannot be empty.")

    author_text = author if author else "Unknown"

    prompt = f"""
    You are the literary analyst for LibrArIan,
    an intelligent book recommendation system.

    Analyse the following book:

    Title: {title}
    Author: {author_text}

    Create a detailed literary profile.

    Analyse these characteristics:

    1. Genre and subgenres
    2. Plot summary
    3. Major themes
    4. Main protagonist and personality
    5. Setting
    6. Writing style
    7. Pacing
    8. Romance
    9. Character development
    10. Power progression (if applicable)
    11. Whether it is part of a series
    12. Series name, length and status

    IMPORTANT:
    - Be as factually accurate as possible.
    - Do not invent characters or plot details.
    - If you are uncertain, leave the relevant
      fields empty or set them to None.
    - Use a confidence score between 0 and 1.
    - Focus on information useful for recommending
      similar books.
    """

    response = client.responses.parse(
        model="gpt-4.1-mini",
        input=[
            {
                "role": "system",
                "content": (
                    "You are an expert literary analyst. "
                    "Return accurate, structured book analyses."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        text_format=StoryProfile
    )

    book_profile = response.output_parsed

    if book_profile is None:
        raise RuntimeError(
            "OpenAI did not return a valid book profile."
        )

    return book_profile