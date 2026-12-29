
from database import get_all_books, get_reader_ratings


def recommend_books(reader_id, ratings=None, preferences=None):

    # Get all available books
    all_books = get_all_books()

    # Get books the reader has already rated
    if ratings is None:
        ratings = get_reader_ratings(reader_id)

    # Exclude books already in the reader's library
    read_book_ids = {
        book["book_id"] for book in ratings
    }

    candidates = [
        book for book in all_books
        if book["id"] not in read_book_ids
    ]

    # Extract genres from highly rated books
    favourite_genres = set()

    for book in ratings:

        if book["rating"] >= 4:

            from json import loads

            profile = loads(book["profile"])

            for genre in profile.get("genre", []):
                favourite_genres.add(genre.lower())

    # Score unread books
    recommendations = []

    for book in candidates:

        from json import loads

        profile = loads(book["profile"])

        genres = {
            genre.lower()
            for genre in profile.get("genre", [])
        }

        score = len(genres.intersection(favourite_genres))

        recommendations.append({
            "title": book["title"],
            "author": book["author"],
            "score": score,
            "profile": profile
        })

    # Highest matching score first
    recommendations.sort(
        key=lambda book: book["score"],
        reverse=True
    )

    return recommendations[:10]
