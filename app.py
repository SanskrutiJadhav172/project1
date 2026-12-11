from datetime import date
from flask import Flask, render_template, request, redirect, url_for
from database import create_tables, get_connection

app = Flask(__name__)
create_tables()


@app.route("/")
def home():
    return redirect(url_for("books"))


@app.route("/books", methods=["GET", "POST"])
def books():
    connection = get_connection()

    if request.method == "POST":
        title = request.form["title"].strip()
        author = request.form["author"].strip()
        category = request.form["category"].strip()
        total_copies = int(request.form["total_copies"])

        connection.execute(
            """
            INSERT INTO books (title, author, category, total_copies, available_copies)
            VALUES (?, ?, ?, ?, ?)
            """,
            (title, author, category, total_copies, total_copies),
        )
        connection.commit()
        connection.close()

        return redirect(url_for("books"))

    search = request.args.get("search", "").strip()

    book_list = connection.execute(
        """
        SELECT * FROM books
        WHERE title LIKE ? OR author LIKE ? OR category LIKE ?
        ORDER BY title
        """,
        (f"%{search}%", f"%{search}%", f"%{search}%"),
    ).fetchall()

    connection.close()

    return render_template("books.html", books=book_list, search=search)

@app.route("/students", methods=["GET", "POST"])
def students():
    connection = get_connection()

    if request.method == "POST":
        student_id = request.form["student_id"].strip()
        name = request.form["name"].strip()
        course = request.form["course"].strip()
        email = request.form["email"].strip()

        try:
            connection.execute(
                """
                INSERT INTO students (student_id, name, course, email)
                VALUES (?, ?, ?, ?)
                """,
                (student_id, name, course, email),
            )
            connection.commit()
        except Exception:
            connection.close()
            return "Could not add student. Check that the student ID is not already registered."

        connection.close()
        return redirect(url_for("students"))

    student_list = connection.execute(
        "SELECT * FROM students ORDER BY name"
    ).fetchall()
    connection.close()

    return render_template("students.html", students=student_list)
@app.route("/issue", methods=["GET", "POST"])
def issue_book():
    connection = get_connection()
    message = None

    if request.method == "POST":
        student_id = request.form["student_id"]
        book_id = request.form["book_id"]
        due_date = request.form["due_date"]

        book = connection.execute(
            "SELECT available_copies FROM books WHERE book_id = ?",
            (book_id,),
        ).fetchone()

        if book is None or book["available_copies"] < 1:
            message = "That book is not available."
        else:
            connection.execute(
                """
                INSERT INTO issue_records
                    (book_id, student_id, issue_date, due_date)
                VALUES (?, ?, ?, ?)
                """,
                (book_id, student_id, date.today().isoformat(), due_date),
            )
            connection.execute(
                "UPDATE books SET available_copies = available_copies - 1 WHERE book_id = ?",
                (book_id,),
            )
            connection.commit()
            message = "Book issued successfully."

    books = connection.execute(
        "SELECT * FROM books WHERE available_copies > 0 ORDER BY title"
    ).fetchall()

    students = connection.execute(
        "SELECT * FROM students ORDER BY name"
    ).fetchall()

    connection.close()
    return render_template("issue.html", books=books, students=students, message=message)


@app.route("/returns")
def returns():
    connection = get_connection()

    records = connection.execute(
        """
        SELECT issue_records.record_id,
               issue_records.issue_date,
               issue_records.due_date,
               books.title,
               students.name,
               students.student_id
        FROM issue_records
        JOIN books ON books.book_id = issue_records.book_id
        JOIN students ON students.student_id = issue_records.student_id
        WHERE issue_records.return_date IS NULL
        ORDER BY issue_records.due_date
        """
    ).fetchall()

    connection.close()
    return render_template("returns.html", records=records)


@app.route("/return/<int:record_id>", methods=["POST"])
def return_book(record_id):
    connection = get_connection()

    record = connection.execute(
        """
        SELECT book_id FROM issue_records
        WHERE record_id = ? AND return_date IS NULL
        """,
        (record_id,),
    ).fetchone()

    if record:
        connection.execute(
            "UPDATE issue_records SET return_date = ? WHERE record_id = ?",
            (date.today().isoformat(), record_id),
        )
        connection.execute(
            "UPDATE books SET available_copies = available_copies + 1 WHERE book_id = ?",
            (record["book_id"],),
        )
        connection.commit()

    connection.close()
    return redirect(url_for("returns"))
if __name__ == "__main__":
    app.run(debug=True)