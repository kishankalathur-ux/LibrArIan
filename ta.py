from book_analyzer import analyze_book


book = analyze_book(
    title="Harry Potter and the Philosopher's Stone",
    author="J.K. Rowling"
)

print("\n========== BOOK ANALYSIS ==========\n")

print("Title:", book.title)
print("Author:", book.author)

print("Genres:", book.genre)

print("Plot:", book.plot_summary)

print("Themes:", book.themes)

print("Setting:", book.setting)

print("Writing Style:", book.writing_style)

print("Pacing:", book.pacing)

print("Romance:", book.romance)

print("Character Development:", book.character_development)

print("Power Progression:", book.power_progression)

print("Is Series:", book.is_series)

print("Series Name:", book.series_name)

print("Series Length:", book.series_length)

print("Series Status:", book.series_status)

print("Confidence:", book.confidence)

if book.protagonist:
    print("\nMain Character:")
    print("Name:", book.protagonist.name)
    print("Age:", book.protagonist.age)
    print("Role:", book.protagonist.role)
    print("Personality:", book.protagonist.personality)

print("\n===================================")