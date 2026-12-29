from recommendation_engine import analyze_reading_history
import json



my_books = [
    {
        "title": "The Name of the Wind",
        "author": "Patrick Rothfuss",
        "rating": 5
    },
    {
        "title": "The Way of Kings",
        "author": "Brandon Sanderson",
        "rating": 5
    },
    {
        "title": "The Lies of Locke Lamora",
        "author": "Scott Lynch",
        "rating": 4
    }
]


result = analyze_reading_history(my_books)


print("\n========== LITERARY DNA ==========\n")

print(json.dumps(
    result["reader_profile"],
    indent=4
))


print("\n========== PERSONALIZED RECOMMENDATIONS ==========\n")

for book in result["recommendations"]["recommendations"]:

    print(f"\n{book['title']} — {book['author']}")

    print(f"Match: {book['similarity_score']}%")

    print(f"Category: {book['discovery_category']}")

    print(f"Why: {book['why_recommended']}")

    print(f"Literary connections: {book['literary_connections']}")

    print("-" * 60)