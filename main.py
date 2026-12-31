from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify
)

# MADE A CHANGE, does this update in Github?


from pathlib import Path
import os
import json

# Database functions
from database import (
    initialize_database,
    create_reader,
    get_reader_by_username,
    get_reader,
    get_readers,
    get_reader_ratings,
    get_all_books,
    get_reader_statistics,
    get_preferences,
    save_preferences,
    add_rating,
    delete_rating,
    update_presence,
    send_friend_request,
    accept_friend_request,
    remove_friend,
    get_friendships,
    are_friends,
    send_message,
    get_conversation,
    get_unread_message_count,
    delete_reader,
    verify_reader_password,
    set_reader_password,
    create_series,
    get_reader_series,
    add_series_book,
    delete_series,
    delete_series_book
)

# Models
from models import StoryProfile


# --------------------------------------------------
# APPLICATION SETUP
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static")
)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "change-this-to-a-random-secret-key"
)


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

initialize_database()


@app.context_processor
def social_context():
    if not logged_in():
        return {}

    reader_id = session["reader_id"]
    friendships = get_friendships(reader_id)
    return {
        "friends_bar": friendships,
        "unread_message_count": get_unread_message_count(reader_id)
    }


import sqlite3
from flask import session

@app.before_request
def keep_reader_present():
    reader_id = session.get("reader_id")
    if reader_id:
        try:
            update_presence(reader_id)
        except sqlite3.IntegrityError:
            # Database was reset or user was deleted; clear the stale session
            session.pop("reader_id", None)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def logged_in():
    return "reader_id" in session


def current_reader():
    if not logged_in():
        return None

    return get_reader(session["reader_id"])


def login_required():
    if not logged_in():
        flash("Please log in first.", "warning")
        return False

    return True


def get_preferences_data(reader_id):
    """Return saved reader preferences as a dictionary."""

    saved = get_preferences(reader_id)

    if not saved:
        return {}

    if isinstance(saved, dict):
        return saved

    if hasattr(saved, "model_dump"):
        return saved.model_dump()

    return {}

# --------------------------------------------------
# LOGIN / ACCOUNT CREATION
# --------------------------------------------------

@app.route("/")
def home():
    if logged_in():
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if logged_in():
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get("password", "")

        if not username:
            flash("Please enter a username.", "error")
            return redirect(url_for("login"))

        if not password:
            flash("Please enter a password.", "error")
            return redirect(url_for("login"))

        reader = get_reader_by_username(username)

        if reader is None:
            flash("We couldn't find that account. Please sign up first.", "error")
            return redirect(url_for("login"))

        if not verify_reader_password(reader, password):
            flash("Incorrect username or password.", "error")
            return redirect(url_for("login"))

        if not reader.get("password_hash"):
            set_reader_password(reader["id"], password)

        session["reader_id"] = reader["id"]

        flash("Welcome to LibrArIan!", "success")

        return redirect(url_for("dashboard"))

    return render_template("login.html")

    

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if logged_in():
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username:
            flash("Please enter a username.", "error")
            return redirect(url_for("signup"))
        if len(username) > 50:
            flash("Usernames must be 50 characters or fewer.", "error")
            return redirect(url_for("signup"))
        if len(password) < 6 or len(password) > 128:
            flash("Passwords must be between 6 and 128 characters.", "error")
            return redirect(url_for("signup"))
        if get_reader_by_username(username):
            flash("That username is already taken. Please log in instead.", "error")
            return redirect(url_for("signup"))

        try:
            reader_id = create_reader(username, password)
        except sqlite3.IntegrityError:
            flash("That username is already taken. Please choose another.", "error")
            return redirect(url_for("signup"))

        session["reader_id"] = reader_id
        flash("Your account is ready. Welcome to LibrArIan!", "success")
        return redirect(url_for("dashboard"))

    return render_template("signup.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash("You have logged out.", "success")

    return redirect(url_for("login"))


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():

    if not login_required():
        return redirect(url_for("login"))

    reader = current_reader()

    if reader is None:
        session.clear()
        return redirect(url_for("login"))

    ratings = get_reader_ratings(reader["id"])

    statistics = get_reader_statistics(reader["id"])

    return render_template(
        "dashboard.html",
        reader=reader,
        ratings=ratings,
        statistics=statistics
    )


# --------------------------------------------------
# PERSONAL LIBRARY
# --------------------------------------------------

@app.route("/library")
def library():

    if not login_required():
        return redirect(url_for("login"))

    reader = current_reader()

    books = get_reader_ratings(reader["id"])

    return render_template(
        "library.html",
        reader=reader,
        books=books
    )


# --------------------------------------------------
# ADD A BOOK
# --------------------------------------------------

@app.route("/add-book", methods=["GET", "POST"])
def add_book_route():

    if not login_required():
        return redirect(url_for("login"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        author = request.form.get("author", "").strip()

        rating = request.form.get("rating", "3")

        if not title:
            flash("Book title is required.", "error")
            return redirect(url_for("library"))

        try:
            rating = float(rating)

            if not 1 <= rating <= 5:
                raise ValueError()

        except ValueError:
            flash("Rating must be between 1 and 5.", "error")
            return redirect(url_for("library"))

        book = StoryProfile(
            title=title,
            author=author or None
        )

        from database import add_book as save_book

        save_book(book)

        # Find the saved book
        books = get_all_books()

        book_record = next(
            (
                item for item in books
                if item["title"] == title
                and item["author"] == (author or None)
            ),
            None
        )

        if book_record is None:
            flash("Could not find the saved book.", "error")
            return redirect(url_for("library"))

        add_rating(
            session["reader_id"],
            book_record["id"],
            rating
        )

        flash("Book added to your library!", "success")

        return redirect(url_for("library"))

    return render_template(
        "add_book.html",
        reader=current_reader()
    )


# --------------------------------------------------
# REMOVE A BOOK
# --------------------------------------------------

@app.route("/remove-book/<int:book_id>", methods=["POST"])
def remove_book(book_id):

    if not login_required():
        return redirect(url_for("login"))

    # Only remove a rating belonging to this reader
    delete_rating(
        session["reader_id"],
        book_id
    )

    flash("Book removed from your library.", "success")

    return redirect(url_for("library"))


# --------------------------------------------------
# READING PROFILE
# --------------------------------------------------

@app.route("/profile")
def profile():

    if not login_required():
        return redirect(url_for("login"))

    reader = current_reader()

    ratings = get_reader_ratings(reader["id"])

    statistics = get_reader_statistics(reader["id"])

    preferences = get_preferences_data(reader["id"])

    return render_template(
        "profile.html",
        reader=reader,
        ratings=ratings,
        statistics=statistics,
        preferences=preferences
    )


# --------------------------------------------------
# READER PREFERENCES
# --------------------------------------------------

@app.route("/preferences", methods=["GET", "POST"])
def preferences():

    if not login_required():
        return redirect(url_for("login"))

    reader = current_reader()

    if request.method == "POST":

        from models import ReaderPreferences

        preferences_data = ReaderPreferences(
            favourite_genres=request.form.getlist("genres"),
            favourite_themes=request.form.getlist("themes"),
            preferred_pacing=request.form.get("pacing") or None,
            preferred_writing_style=request.form.get("writing_style") or None
        )

        save_preferences(
            reader["id"],
            preferences_data
        )

        flash("Preferences saved successfully!", "success")

        return redirect(url_for("profile"))

    saved_preferences = get_preferences_data(reader["id"])

    return render_template(
        "preferences.html",
        reader=reader,
        preferences=saved_preferences
    )


# --------------------------------------------------
# BOOK RECOMMENDATIONS
# --------------------------------------------------


# --------------------------------------------------
# BOOK RECOMMENDATIONS
# --------------------------------------------------

@app.route("/recommendations")
def recommendations():

    if not login_required():
        return redirect(url_for("login"))

    reader = current_reader()

    ratings = get_reader_ratings(reader["id"])

    preferences = get_preferences_data(reader["id"])

    from recommendation_engine import analyze_reading_history

    try:

        result = analyze_reading_history(
            reader_id=reader["id"],
            ratings=ratings,
            preferences=preferences
        )

        return render_template(
            "recommendations.html",
            reader=reader,
            recommendations=result["recommendations"],
            liked_books=result["liked_books"],
            disliked_books=result["disliked_books"],
            literary_dna=result["literary_dna"],
            reader_identity=result["reader_identity"],
            recommendation_strategy=result["recommendation_strategy"],
            ratings=ratings,
            preferences=preferences
        )

    except Exception as error:

        print("LibrArIan recommendation error:", error)

        flash(
            "LibrArIan encountered a problem generating recommendations.",
            "error"
        )

        return render_template(
            "recommendations.html",
            reader=reader,
            recommendations=[],
            liked_books=[],
            disliked_books=[],
            literary_dna=None,
            reader_identity="",
            recommendation_strategy="",
            ratings=ratings,
            preferences=preferences
        )


# --------------------------------------------------
# OTHER READERS
# --------------------------------------------------

@app.route("/readers")
def readers():

    if not login_required():
        return redirect(url_for("login"))

    all_readers = get_readers()

    reader_id = session["reader_id"]
    friendships = get_friendships(reader_id)
    return render_template(
        "friends.html",
        reader=current_reader(),
        all_readers=all_readers,
        friendships=friendships
    )


@app.route("/friends", methods=["GET", "POST"])
def friends():
    if not login_required():
        return redirect(url_for("login"))

    reader_id = session["reader_id"]

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        if not username:
            flash("Enter a username.", "error")
            return redirect(url_for("friends"))

        target = get_reader_by_username(username)
        if target is None:
            flash("No reader found with that username.", "error")
        elif target["id"] == reader_id:
            flash("You cannot add yourself.", "error")
        else:
            added = send_friend_request(reader_id, target["id"])
            if added:
                flash(f"Friend request sent to {target['username']}.", "success")
            else:
                flash("You are already friends or already have a pending request.", "warning")

        return redirect(url_for("friends"))

    return render_template(
        "friends.html",
        reader=current_reader(),
        all_readers=get_readers(),
        friendships=get_friendships(reader_id)
    )


@app.route("/friends/<int:requester_id>/accept", methods=["POST"])
def accept_friend(requester_id):
    if not login_required():
        return redirect(url_for("login"))

    if accept_friend_request(session["reader_id"], requester_id):
        flash("Friend request accepted.", "success")
    else:
        flash("That friend request is no longer available.", "warning")
    return redirect(url_for("friends"))


@app.route("/friends/<int:other_id>/remove", methods=["POST"])
def remove_friend_route(other_id):
    if not login_required():
        return redirect(url_for("login"))

    if remove_friend(session["reader_id"], other_id):
        flash("Friend removed.", "success")
    else:
        flash("No friendship found.", "warning")
    return redirect(url_for("friends"))


@app.route("/reader/<int:reader_id>")
def reader_profile(reader_id):
    if not login_required():
        return redirect(url_for("login"))

    profile_reader = get_reader(reader_id)
    if profile_reader is None:
        return render_template("404.html"), 404

    is_self = session["reader_id"] == reader_id
    friends_only = are_friends(session["reader_id"], reader_id)

    return render_template(
        "reader_profile.html",
        reader=current_reader(),
        profile_reader=profile_reader,
        ratings=get_reader_ratings(reader_id) if is_self or friends_only else [],
        statistics=get_reader_statistics(reader_id),
        are_friends=friends_only,
        is_self=is_self
    )


@app.route("/chat/<int:other_id>", methods=["GET", "POST"])
def chat(other_id):
    if not login_required():
        return redirect(url_for("login"))

    reader_id = session["reader_id"]
    if not are_friends(reader_id, other_id):
        flash("You can only chat with accepted friends.", "warning")
        return redirect(url_for("friends"))

    other_reader = get_reader(other_id)
    if other_reader is None:
        return render_template("404.html"), 404

    if request.method == "POST":
        message = request.form.get("message", "")
        try:
            send_message(reader_id, other_id, message)
        except ValueError as error:
            flash(str(error), "error")
        return redirect(url_for("chat", other_id=other_id))

    return render_template(
        "chat.html",
        reader=current_reader(),
        other_reader=other_reader,
        messages=get_conversation(reader_id, other_id)
    )


@app.route("/presence/heartbeat", methods=["POST"])
def presence_heartbeat():
    if not logged_in():
        return jsonify({"ok": False}), 401

    update_presence(session["reader_id"])
    return jsonify({"ok": True})


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

@app.route("/settings", methods=["GET", "POST"])
def settings():
    if not login_required():
        return redirect(url_for("login"))

    reader = current_reader()

    if reader is None:
        session.clear()
        return redirect(url_for("login"))

    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "theme":
            theme = request.form.get("theme", "green")
            if theme not in ("original", "green", "blue"):
                theme = "green"

            session["theme"] = theme
            flash("Color scheme updated.", "success")
            return redirect(url_for("settings"))

        if action == "delete":
            confirmation = request.form.get("confirmation", "").strip()

            if confirmation != reader["username"]:
                flash("Type your exact username to confirm deletion.", "error")
                return redirect(url_for("settings"))

            if delete_reader(reader["id"]):
                session.clear()
                flash("Your account and all associated data have been deleted.", "success")
                return redirect(url_for("login"))

            flash("Your account could not be deleted.", "error")

        if action == "password":
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")

            if not verify_reader_password(reader, current_password):
                flash("The current password is incorrect.", "error")
                return redirect(url_for("settings"))

            if len(new_password) < 6:
                flash("Your new password must contain at least 6 characters.", "error")
                return redirect(url_for("settings"))

            set_reader_password(reader["id"], new_password)
            flash("Password updated successfully.", "success")
            return redirect(url_for("settings"))

    statistics = get_reader_statistics(reader["id"])
    friendships = get_friendships(reader["id"])
    accepted_friends = sum(
        1 for friendship in friendships
        if friendship.get("status") == "accepted"
    )
    preferences = get_preferences(reader["id"])

    return render_template(
        "settings.html",
        reader=reader,
        statistics=statistics,
        accepted_friends=accepted_friends,
        preferences=preferences,
        theme=session.get("theme", "green")
    )


# --------------------------------------------------
# READING SERIES
# --------------------------------------------------

@app.route("/series", methods=["GET", "POST"])
def series():

    if not login_required():
        return redirect(url_for("login"))

    reader = current_reader()

    if reader is None:
        session.clear()
        return redirect(url_for("login"))

    if request.method == "POST":
        action = request.form.get("action", "")

        try:
            if action == "create_series":
                create_series(reader["id"], request.form.get("series_name", ""))
                flash("Series created.", "success")

            elif action == "add_book":
                add_series_book(
                    int(request.form.get("series_id", "0")),
                    reader["id"],
                    request.form.get("title", ""),
                    request.form.get("author", ""),
                    request.form.get("rating", "3"),
                    request.form.get("position", "0")
                )
                flash("Book added to the series.", "success")

            elif action == "delete_series":
                delete_series(
                    int(request.form.get("series_id", "0")),
                    reader["id"]
                )
                flash("Series deleted.", "success")

            elif action == "delete_book":
                delete_series_book(
                    int(request.form.get("book_id", "0")),
                    reader["id"]
                )
                flash("Book removed from the series.", "success")

        except (ValueError, TypeError) as error:
            flash(str(error), "error")

        return redirect(url_for("series"))

    return render_template(
        "series.html",
        reader=reader,
        series=get_reader_series(reader["id"])
    )


# --------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(404)
def page_not_found(error):

    return render_template("404.html"), 404


@app.errorhandler(500)
def internal_error(error):

    return render_template("500.html"), 500


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
