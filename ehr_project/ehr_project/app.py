from flask import Flask, render_template, request, redirect, session, send_from_directory
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---------- DATABASE ----------
def get_db():
    return sqlite3.connect("ehr.db")

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        phone TEXT,
        email TEXT,
        name TEXT,
        password TEXT,
        role TEXT,
        gender TEXT,
        PRIMARY KEY (phone, role)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id TEXT,
        hospital TEXT,
        issue TEXT,
        medicine TEXT,
        file TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------- LOGIN ----------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form["phone"].strip()
        password = request.form["password"].strip()
        role = request.form["role"].strip().lower()

        conn = get_db()

        # DEBUG - ALL USERS
        all_users = conn.execute("SELECT phone, role FROM users").fetchall()
        print("ALL USERS:", all_users)

        user = conn.execute(
            "SELECT * FROM users WHERE phone=? AND role=?",
            (phone, role)
        ).fetchone()

        conn.close()

        print("LOGIN TRY:", phone, role)
        print("FOUND USER:", user)

        if user:
            if user[3] == password:
                session["user"] = phone
                session["role"] = role

                if role == "doctor":
                    return redirect("/doctor_home")
                else:
                    return redirect("/patient_home")

            return "Wrong Password ❌"

        return "User not found ❌"

    return render_template("login.html")

# ---------- ROLE ----------
@app.route("/select_role")
def select_role():
    return render_template("select_role.html")

# ---------- SIGNUP ----------
@app.route("/signup/<role>", methods=["GET", "POST"])
def signup(role):
    role = role.strip().lower()

    if request.method == "POST":
        phone = request.form["phone"].strip()
        email = request.form["email"]
        name = request.form["name"]
        password = request.form["password"].strip()
        gender = request.form["gender"]

        conn = get_db()

        print("SIGNUP:", phone, role)

        try:
            conn.execute(
                "INSERT INTO users VALUES(?,?,?,?,?,?)",
                (phone, email, name, password, role, gender)
            )
            conn.commit()
        except Exception as e:
            print("ERROR:", e)
            conn.close()
            return "Account already exists ❌"

        conn.close()
        return redirect("/")

    return render_template("signup.html", role=role)

# ---------- DASHBOARD ----------
@app.route("/doctor_home")
def doctor_home():
    if "user" not in session:
        return redirect("/")
    return render_template("doctor_home.html")

@app.route("/patient_home")
def patient_home():
    if "user" not in session:
        return redirect("/")
    return render_template("patient_home.html")

# ---------- ADD HISTORY ----------
@app.route("/add_history", methods=["GET", "POST"])
def add_history():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        file = request.files["file"]
        filename = ""

        if file and file.filename != "":
            filename = file.filename
            file.save(os.path.join(UPLOAD_FOLDER, filename))

        conn = get_db()
        conn.execute(
            "INSERT INTO history(patient_id,hospital,issue,medicine,file) VALUES(?,?,?,?,?)",
            (
                session["user"],
                request.form["hospital"],
                request.form["issue"],
                request.form["medicine"],
                filename
            )
        )
        conn.commit()
        conn.close()

        return redirect("/patient_home")

    return render_template("add_history.html")

# ---------- VIEW HISTORY ----------
@app.route("/view_history")
def view_history():
    if "user" not in session:
        return redirect("/")

    conn = get_db()
    data = conn.execute(
        "SELECT * FROM history WHERE patient_id=?",
        (session["user"],)
    ).fetchall()
    conn.close()

    return render_template("view_history.html", data=data)

# ---------- EDIT HISTORY ----------
@app.route("/edit_history/<int:id>", methods=["GET", "POST"])
def edit_history(id):
    if "user" not in session:
        return redirect("/")

    conn = get_db()

    if request.method == "POST":
        conn.execute("""
        UPDATE history SET hospital=?, issue=?, medicine=? WHERE id=?
        """,
        (
            request.form["hospital"],
            request.form["issue"],
            request.form["medicine"],
            id
        ))
        conn.commit()
        conn.close()
        return redirect("/view_history")

    data = conn.execute("SELECT * FROM history WHERE id=?", (id,)).fetchone()
    conn.close()

    return render_template("edit_history.html", data=data)

# ---------- DOCTOR ----------
@app.route("/patients")
def patients():
    if "user" not in session:
        return redirect("/")

    search = request.args.get("search")
    conn = get_db()

    if search:
        data = conn.execute(
            "SELECT * FROM users WHERE phone=? AND role='patient'",
            (search,)
        ).fetchall()
    else:
        data = conn.execute(
            "SELECT * FROM users WHERE role='patient'"
        ).fetchall()

    conn.close()
    return render_template("patients.html", data=data)

@app.route("/patient_view/<pid>")
def patient_view(pid):
    if "user" not in session:
        return redirect("/")

    conn = get_db()
    data = conn.execute(
        "SELECT * FROM history WHERE patient_id=?",
        (pid,)
    ).fetchall()
    conn.close()

    return render_template("patient_view.html", data=data)

# ---------- FILE ----------
@app.route("/file/<filename>")
def file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)