from flask import Flask, render_template, request, redirect, url_for, session 
import matplotlib.pyplot as plt
import pandas as pd
import sqlite3
import os


app = Flask(__name__)

app.secret_key = "secretkey"
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# ---------------- HOME ----------------
@app.route('/')
def index():
    return render_template("index.html")


# ---------------- UPLOAD CSV ----------------
@app.route('/upload_csv', methods=['POST'])
def upload_csv():

    if 'file' not in request.files:
        return "No file uploaded"

    file = request.files['file']

    if file.filename == "":
        return "No file selected"

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(filepath)

    df = pd.read_csv(filepath)

    conn = sqlite3.connect("database.db")

    table_name = file.filename.split('.')[0]
    df.to_sql(table_name, conn,
              if_exists='replace',
              index=False)

    conn.close()

    # 🔥 Store last uploaded table in session
    session["table"] = table_name

    return redirect(url_for("view_table",
                            table=table_name))


# ---------------- VIEW TABLE ----------------
@app.route('/view/<table>')
def view_table(table):

    conn = sqlite3.connect("database.db")
    df = pd.read_sql_query(f"SELECT * FROM {table}", conn)
    conn.close()

    return render_template(
        "view.html",
        tables=df.to_html(classes="data", index=False),
        table_name=table
    )


@app.route('/dashboard/<table>')
def dashboard(table):

    os.makedirs("static", exist_ok=True)

    conn = sqlite3.connect("database.db")
    df = pd.read_sql_query(f"SELECT * FROM {table}", conn)
    conn.close()

    column = df.columns[0]
    counts = df[column].value_counts()

    import matplotlib.pyplot as plt

    # BAR
    plt.figure(figsize=(6,4))
    counts.plot(kind="bar")
    bar_path = f"static/{table}_bar.png"
    plt.savefig(bar_path)
    plt.close()

    # PIE
    plt.figure(figsize=(6,4))
    counts.plot(kind="pie", autopct='%1.1f%%')
    pie_path = f"static/{table}_pie.png"
    plt.savefig(pie_path)
    plt.close()

    return render_template(
        "dashboard.html",
        chart=bar_path,
        pie=pie_path,
        rows=len(df),
        columns=len(df.columns)
    )

@app.route('/open_view')
def open_view():
    table = session.get("table")

    if not table:
        return "No table uploaded yet!"

    return redirect(url_for("view_table", table=table))

@app.route('/smart_search', methods=['GET', 'POST'])
def smart_search():

    table = session.get("table")

    if not table:
        return "No table uploaded yet!"

    conn = sqlite3.connect("database.db")

    if request.method == "POST":
        keyword = request.form["keyword"]

        query = f"""
        SELECT * FROM {table}
        WHERE {" OR ".join([col + " LIKE ?" for col in pd.read_sql_query(f'SELECT * FROM {table} LIMIT 1', conn).columns])}
        """

        df = pd.read_sql_query(query, conn,
                               params=["%"+keyword+"%"] * len(pd.read_sql_query(f'SELECT * FROM {table} LIMIT 1', conn).columns))
    else:
        df = pd.read_sql_query(f"SELECT * FROM {table}", conn)

    conn.close()

    return render_template(
        "search.html",
        tables=df.to_html(classes="data", index=False),
        table_name=table
    )


if __name__ == "__main__":
    app.run(debug=True)