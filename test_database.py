
from database import (
    initialize_database,
    create_reader,
    get_readers
)

initialize_database()

print("Database initialized successfully!")

print("Current readers:")

for reader in get_readers():
    print(reader)
