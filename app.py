from flask import Flask, render_template, request, redirect, url_for, session, g, flash
from flask_mail import Mail, Message
import sqlite3
import os
from datetime import datetime
import pytz

# Initialize Flask app
app = Flask(__name__)
app.secret_key = "your_secret_key"  # Needed for session management

# Database Configuration
DATABASE = "greenbasket.db"

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

# Initialize the database
def init_db():
    with app.app_context():
        db = get_db()
        with open("schema.sql", "r") as f:
            db.executescript(f.read())
        db.commit()

# Flask-Mail Configuration
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = "your_email@gmail.com"  # Replace with your email
app.config["MAIL_PASSWORD"] = "your_email_password"  # Replace with your email password

mail = Mail(app)  # Initialize Flask-Mail

# Function to get store data from SQLite and determine open/close status
def get_stores():
    db = get_db()
    stores = db.execute("SELECT id, name, image, rating, location, offer FROM stores").fetchall()
    
    # Convert data into a list of dictionaries
    store_list = [
        {"id": row["id"], "name": row["name"], "image": row["image"], "rating": row["rating"], "location": row["location"], "offer": row["offer"]}
        for row in stores
    ]
    
    # Get current time in IST
    ist = pytz.timezone("Asia/Kolkata")
    current_time = datetime.now(ist).strftime("%H:%M")  # Format as HH:MM (24-hour)

    # Define fixed opening and closing times
    open_time = "10:00"
    close_time = "15:00"

    # Add open/close status to each store
    for store in store_list:
        store["status"] = "🟢 Open Now" if open_time <= current_time <= close_time else "🔴 Closed"

    return store_list

@app.route("/")
def home():
    stores = get_stores()
    return render_template("index.html", stores=stores)

@app.route("/shop")
def shop():
    db = get_db()
    products = db.execute("SELECT * FROM products").fetchall()
    return render_template("shop.html", products=products)

@app.route("/store")
def store():
    db = get_db()
    stores = get_stores()
    products = db.execute("SELECT * FROM products").fetchall()
    
    # Split products into chunks of 10 per store
    products_per_store = 10
    store_products = {store["id"]: products[i * products_per_store : (i + 1) * products_per_store] for i, store in enumerate(stores)}

    return render_template("store.html", stores=stores, store_products=store_products)
@app.route('/why')
def why():
    return render_template('why.html')  # Make sure 'why.html' exists in the 'templates' folder


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        db = get_db()
        db.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", (username, email, password))
        db.commit()
        return redirect(url_for("login"))
    
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, password)).fetchone()

        if user:
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))
        else:
            return "Invalid Credentials!", 401
    
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    return render_template("index.html", username=user["username"])

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("home"))

@app.route("/products")
def products():
    db = get_db()
    products = db.execute("SELECT * FROM products").fetchall()
    return {"products": [dict(p) for p in products]}

@app.route("/add_product", methods=["POST"])
def add_product():
    name = request.form["name"]
    price = float(request.form["price"])
    stock = int(request.form["stock"])

    db = get_db()
    db.execute("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)", (name, price, stock))
    db.commit()
    return redirect(url_for("products"))

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        message = request.form["message"]

        msg = Message(
            subject="New Contact Form Submission",
            sender=app.config["MAIL_USERNAME"],
            recipients=["your_email@gmail.com"],  # Replace with your email
            body=f"Name: {name}\nEmail: {email}\nPhone: {phone}\nMessage:\n{message}",
        )

        try:
            mail.send(msg)
            flash("Your message has been sent successfully!", "success")
        except Exception as e:
            flash(f"Error sending message: {str(e)}", "danger")

        return redirect(url_for("contact"))

    return render_template("contact.html")

@app.route("/submit_delivery", methods=["POST"])
def submit_delivery():
    address = request.form["address"]
    city = request.form["city"]
    state = request.form["state"]
    mobile = request.form["mobile"]
    No_of_days = request.form["no-of-days"]

    db = get_db()
    db.execute("INSERT INTO delivery_details (address, city, state, mobile, no_of_days) VALUES (?, ?, ?, ?, ?)", 
               (address, city, state, mobile, No_of_days))
    db.commit()
    
    flash("Order placed successfully!", "success")
    return redirect(url_for("store"))


# Run the app
if __name__ == "__main__":
    if not os.path.exists(DATABASE):
        init_db()
    app.run(debug=True)