from database import get_reader_ratings, get_readers

readers = get_readers()

for reader in readers:
    print("\nReader:", reader["username"])

    books = get_reader_ratings(reader["id"])

    for book in books:
        print("\nTitle:", book["title"])
        print("Author:", book["author"])
        print("Rating:", book["rating"])

        print("AI Analysis:")
        print(book["profile"])