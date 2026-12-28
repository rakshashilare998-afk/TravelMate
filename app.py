import csv
from io import StringIO
from flask import Response
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import json
import re
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "travelmate_change_this_secret_key"

DATABASE = "travelmate.db"


# ==================================
# DATABASE CONNECTION
# ==================================

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn
def log_admin_activity(admin_id, action):

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO admin_activity (admin_id, action)
        VALUES (?, ?)
    """, (admin_id, action))

    conn.commit()
    conn.close()

# ==================================
# CREATE DATABASE TABLES
# ==================================

def create_database():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            destination TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            budget REAL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS favourites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            destination_slug TEXT NOT NULL,
            UNIQUE(user_id, destination_slug),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS itineraries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            trip_id INTEGER NOT NULL,
            day_number INTEGER NOT NULL,
            place TEXT NOT NULL,
            activity TEXT,
            notes TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (trip_id) REFERENCES trips(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            trip_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            amount REAL NOT NULL,
            expense_date TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (trip_id) REFERENCES trips(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS destinations (
            slug TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            image TEXT NOT NULL,
            description TEXT NOT NULL,
            about TEXT,
            best_time TEXT,
            attractions TEXT,
            tips TEXT
        )
    """)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS admin_activity (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        admin_id INTEGER NOT NULL,
        action TEXT NOT NULL,
        activity_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (admin_id) REFERENCES admins(id)
    )
""")
    conn.commit()
    conn.close()


create_database()


# ==================================
# DESTINATION DATA
# ==================================

destinations_data = {
    "switzerland": {
        "name": "Switzerland",
        "image": "https://images.unsplash.com/photo-1531366936337-7c912a4589a7",
        "description": "Discover beautiful mountains, peaceful lakes and stunning scenery.",
        "about": "Switzerland is famous for its Alpine mountains, charming villages and beautiful landscapes.",
        "best_time": "April to October",
        "attractions": ["Matterhorn", "Lake Geneva", "Jungfraujoch", "Lucerne"],
        "tips": "Carry warm clothes and explore scenic train journeys."
    },
    "bali": {
        "name": "Bali",
        "image": "https://images.unsplash.com/photo-1537996194471-e657df975ab4",
        "description": "Experience tropical beaches, temples and beautiful sunsets.",
        "about": "Bali is an Indonesian island known for its culture, beaches and green landscapes.",
        "best_time": "April to October",
        "attractions": ["Uluwatu Temple", "Ubud", "Nusa Penida", "Kuta Beach"],
        "tips": "Respect local traditions and carry comfortable footwear."
    },
    "paris": {
        "name": "Paris",
        "image": "https://images.unsplash.com/photo-1502602898657-3e91760cbb34",
        "description": "Explore the romantic streets and iconic landmarks of Paris.",
        "about": "Paris is the capital of France, known for art, fashion and architecture.",
        "best_time": "April to June and September to October",
        "attractions": ["Eiffel Tower", "Louvre Museum", "Notre-Dame", "Arc de Triomphe"],
        "tips": "Learn basic French phrases and use public transport."
    },
    "maldives": {
        "name": "Maldives",
        "image": "https://images.unsplash.com/photo-1514282401047-d79a71a590e8",
        "description": "Enjoy turquoise waters, white beaches and tropical island views.",
        "about": "The Maldives is a tropical island nation in the Indian Ocean.",
        "best_time": "November to April",
        "attractions": ["Malé", "Maafushi", "Banana Reef", "Baa Atoll"],
        "tips": "Check local island rules and plan boat transfers in advance."
    },
    "italy": {
        "name": "Italy",
        "image": "https://images.unsplash.com/photo-1516483638261-f4dbaf036963",
        "description": "Discover historic cities, art and beautiful coastal scenery.",
        "about": "Italy is famous for its history, architecture, food and culture.",
        "best_time": "April to June and September to October",
        "attractions": ["Rome", "Venice", "Florence", "Amalfi Coast"],
        "tips": "Book popular attractions ahead and wear comfortable shoes."
    },
    "japan": {
        "name": "Japan",
        "image": "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e",
        "description": "Explore ancient temples, modern cities and cherry blossoms.",
        "about": "Japan blends traditional culture with modern technology.",
        "best_time": "March to May and September to November",
        "attractions": ["Mount Fuji", "Kyoto", "Tokyo", "Osaka"],
        "tips": "Keep your transport card handy and follow local etiquette."
    },
    "dubai": {
        "name": "Dubai",
        "image": "https://images.unsplash.com/photo-1512453979798-5ea266f8880c",
        "description": "Experience modern architecture and desert landscapes.",
        "about": "Dubai is a city in the United Arab Emirates known for its skyline and shopping.",
        "best_time": "November to March",
        "attractions": ["Burj Khalifa", "Dubai Mall", "Palm Jumeirah", "Dubai Marina"],
        "tips": "Dress respectfully at cultural sites."
    },
    "thailand": {
        "name": "Thailand",
        "image": "https://images.unsplash.com/photo-1528181304800-259b08848526",
        "description": "Discover tropical islands, temples and lively markets.",
        "about": "Thailand is known for its beaches, temples and rich cultural traditions.",
        "best_time": "November to February",
        "attractions": ["Bangkok", "Phuket", "Krabi", "Chiang Mai"],
        "tips": "Carry light clothing and respect temple customs."
    },
    "norway": {
        "name": "Norway",
        "image": "https://images.unsplash.com/photo-1518837695005-2083093ee35b",
        "description": "Enjoy fjords, mountains and spectacular natural scenery.",
        "about": "Norway is famous for its fjords, northern lights and outdoor landscapes.",
        "best_time": "May to September",
        "attractions": ["Geirangerfjord", "Bergen", "Tromsø", "Oslo"],
        "tips": "Check weather forecasts and pack layers."
    },
    "london": {
        "name": "London",
        "image": "https://images.unsplash.com/photo-1513635269975-59663e0ac1ad",
        "description": "Explore historic landmarks and vibrant city life.",
        "about": "London is the capital of the United Kingdom, rich in history and culture.",
        "best_time": "May to September",
        "attractions": ["Big Ben", "Tower Bridge", "British Museum", "London Eye"],
        "tips": "Carry an umbrella and use the Underground."
    },
    "venice": {
        "name": "Venice",
        "image": "https://images.unsplash.com/photo-1514890547357-a9ee288728e0",
        "description": "Experience romantic canals and historic architecture.",
        "about": "Venice is an Italian city built across a group of islands.",
        "best_time": "April to June and September to October",
        "attractions": ["Grand Canal", "St Mark's Basilica", "Rialto Bridge", "Doge's Palace"],
        "tips": "Wear comfortable walking shoes."
    },
    "new-zealand": {
        "name": "New Zealand",
        "image": "https://images.unsplash.com/photo-1469521669194-babb45599def",
        "description": "Discover breathtaking mountains, lakes and green valleys.",
        "about": "New Zealand is known for its diverse landscapes and outdoor adventures.",
        "best_time": "December to February",
        "attractions": ["Milford Sound", "Queenstown", "Lake Tekapo", "Rotorua"],
        "tips": "Plan for changing weather."
    },
    "agra": {
        "name": "Agra",
        "image": "https://images.unsplash.com/photo-1564507592333-c60657eea523",
        "description": "Visit the magnificent Taj Mahal and historic monuments.",
        "about": "Agra is a historic Indian city known for Mughal architecture.",
        "best_time": "October to March",
        "attractions": ["Taj Mahal", "Agra Fort", "Mehtab Bagh", "Fatehpur Sikri"],
        "tips": "Visit popular monuments early."
    },
    "jaipur": {
        "name": "Jaipur",
        "image": "https://images.unsplash.com/photo-1599661046827-dacff0c0f09a",
        "description": "Explore royal palaces, colourful markets and forts.",
        "about": "Jaipur is Rajasthan's Pink City, famous for its heritage and architecture.",
        "best_time": "October to March",
        "attractions": ["Hawa Mahal", "Amber Fort", "City Palace", "Jantar Mantar"],
        "tips": "Explore local markets and carry water."
    },
    "goa": {
        "name": "Goa",
        "image": "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2",
        "description": "Enjoy scenic beaches, Portuguese heritage and coastal views.",
        "about": "Goa is an Indian coastal state known for its beaches and historic churches.",
        "best_time": "November to February",
        "attractions": ["Baga Beach", "Fort Aguada", "Old Goa", "Dudhsagar Falls"],
        "tips": "Follow beach safety notices."
    },
    "manali": {
        "name": "Manali",
        "image": "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23",
        "description": "Experience mountain views, valleys and peaceful surroundings.",
        "about": "Manali is a hill town in Himachal Pradesh surrounded by the Himalayas.",
        "best_time": "March to June",
        "attractions": ["Solang Valley", "Hadimba Temple", "Old Manali", "Rohtang region"],
        "tips": "Check road and weather conditions before travelling."
    },
    "kerala": {
        "name": "Kerala",
        "image": "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944",
        "description": "Discover beautiful backwaters, green hills and peaceful beaches.",
        "about": "Kerala is known for its backwaters, tea gardens and natural beauty.",
        "best_time": "September to March",
        "attractions": ["Alleppey", "Munnar", "Kochi", "Wayanad"],
        "tips": "Carry light rain protection."
    },
    "sydney": {
        "name": "Sydney",
        "image": "https://images.unsplash.com/photo-1506973035872-a4ec16b8e8d9",
        "description": "Explore beautiful harbours and famous coastal landmarks.",
        "about": "Sydney is Australia's largest city, known for its harbour and beaches.",
        "best_time": "September to November and March to May",
        "attractions": ["Sydney Opera House", "Harbour Bridge", "Bondi Beach", "Darling Harbour"],
        "tips": "Use public transport."
    },
    "new-york": {
        "name": "New York",
        "image": "https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9",
        "description": "Discover iconic skyscrapers and energetic city streets.",
        "about": "New York City is a major cultural and financial centre in the United States.",
        "best_time": "April to June and September to November",
        "attractions": ["Central Park", "Times Square", "Statue of Liberty", "Empire State Building"],
        "tips": "Plan journeys by neighbourhood."
    },
    "amsterdam": {
        "name": "Amsterdam",
        "image": "https://images.unsplash.com/photo-1512470876302-972faa2aa9a4",
        "description": "Explore canals, museums and charming historic streets.",
        "about": "Amsterdam is the capital of the Netherlands, known for its canals and art.",
        "best_time": "April to May and September to November",
        "attractions": ["Canal Ring", "Rijksmuseum", "Anne Frank House", "Vondelpark"],
        "tips": "Respect cycling lanes."
    },
    "santorini": {
        "name": "Santorini",
        "image": "https://images.unsplash.com/photo-1533105079780-92b9be482077",
        "description": "Enjoy whitewashed buildings and beautiful sea views.",
        "about": "Santorini is a Greek island famous for its villages and volcanic scenery.",
        "best_time": "April to October",
        "attractions": ["Oia", "Fira", "Red Beach", "Akrotiri"],
        "tips": "Wear comfortable shoes."
    },
    "chicago": {
        "name": "Chicago",
        "image": "https://images.unsplash.com/photo-1494522358652-f30e61a60313",
        "description": "Discover impressive architecture and lakeside views.",
        "about": "Chicago is a major American city on the shore of Lake Michigan.",
        "best_time": "May to October",
        "attractions": ["Millennium Park", "Navy Pier", "Art Institute", "Willis Tower"],
        "tips": "Check seasonal weather."
    },
    "fiji": {
        "name": "Fiji",
        "image": "https://images.unsplash.com/photo-1500375592092-40eb2168fd21",
        "description": "Relax among tropical islands and clear blue waters.",
        "about": "Fiji is an island country in the South Pacific known for its beaches and reefs.",
        "best_time": "May to October",
        "attractions": ["Mamanuca Islands", "Yasawa Islands", "Coral Coast", "Suva"],
        "tips": "Check boat schedules."
    },
    "barcelona": {
        "name": "Barcelona",
        "image": "https://images.unsplash.com/photo-1583422409516-2895a77efded",
        "description": "Explore colourful architecture, art and Mediterranean culture.",
        "about": "Barcelona is a Spanish city known for its architecture and lively streets.",
        "best_time": "May to June and September to October",
        "attractions": ["Sagrada Família", "Park Güell", "Casa Batlló", "Gothic Quarter"],
        "tips": "Use public transport."
    }
}


def seed_destinations():
    conn = get_db_connection()

    for slug, destination in destinations_data.items():
        conn.execute("""
            INSERT OR IGNORE INTO destinations
            (slug, name, image, description, about, best_time, attractions, tips)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            slug,
            destination["name"],
            destination["image"],
            destination["description"],
            destination["about"],
            destination["best_time"],
            json.dumps(destination["attractions"]),
            destination["tips"]
        ))

    conn.commit()
    conn.close()


def destination_row_to_dict(row):
    if row is None:
        return None

    destination = dict(row)

    try:
        destination["attractions"] = json.loads(
            destination.get("attractions") or "[]"
        )
    except (TypeError, json.JSONDecodeError):
        destination["attractions"] = []

    return destination


seed_destinations()
# ==================================
# HOME PAGE
# ==================================

@app.route('/')
def home():
    return render_template('index.html')


# ==================================
# DESTINATIONS PAGE
# ==================================

@app.route('/destinations')
def destinations():
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT * FROM destinations
        ORDER BY name
    """).fetchall()

    conn.close()

    all_destinations = [
        destination_row_to_dict(row) for row in rows
    ]

    return render_template(
        'destinations.html',
        destinations=all_destinations
    )


# ==================================
# DESTINATION DETAILS
# ==================================

@app.route('/destination/<slug>')
def destination_details(slug):
    conn = get_db_connection()

    row = conn.execute("""
        SELECT * FROM destinations
        WHERE slug = ?
    """, (slug,)).fetchone()

    conn.close()

    destination = destination_row_to_dict(row)

    if destination is None:
        return "Destination not found", 404

    return render_template(
        'destination_details.html',
        destination=destination
    )


# ==================================
# USER REGISTRATION
# ==================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not name or not email or not password:
            flash("Please fill in all required fields.")
            return redirect(url_for('register'))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for('register'))

        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, hashed_password))

            conn.commit()

            flash("Registration successful! Please login.")
            return redirect(url_for('login'))

        except sqlite3.IntegrityError:
            flash("This email is already registered.")

        finally:
            conn.close()

    return render_template('register.html')


# ==================================
# USER LOGIN
# ==================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users
            WHERE email = ?
        """, (email,)).fetchone()

        conn.close()

        if user and check_password_hash(user['password'], password):

            session.clear()
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']

            flash("Welcome back, " + user['name'] + "!")
            return redirect(url_for('dashboard'))

        flash("Invalid email or password.")

    return render_template('login.html')


# ==================================
# ADMIN LOGIN
# ==================================

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        conn = get_db_connection()

        admin = conn.execute("""
            SELECT * FROM admins
            WHERE email = ?
        """, (email,)).fetchone()

        conn.close()

        if admin and check_password_hash(admin['password'], password):

            session.clear()
            session['admin_id'] = admin['id']
            log_admin_activity(
    admin['id'],
    "Admin logged in"
)
            session['admin_name'] = admin['name']

            return redirect(url_for('admin_dashboard'))

        flash("Invalid admin email or password.")

    return render_template('admin_login.html')
@app.route('/admin_profile', methods=['GET', 'POST'])
def admin_profile():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    admin = conn.execute(
        "SELECT * FROM admins WHERE id = ?",
        (session['admin_id'],)
    ).fetchone()

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']

        try:
            conn.execute("""
                UPDATE admins
                SET name = ?, email = ?
                WHERE id = ?
            """, (name, email, session['admin_id']))

            conn.commit()
            log_admin_activity(
    session['admin_id'],
    "Admin profile updated"
)
            conn.close()

            flash("Admin profile updated successfully!", "success")
            return redirect(url_for('admin_dashboard'))

        except sqlite3.IntegrityError:
            conn.close()
            flash("This email is already in use.", "error")

    conn.close()

    return render_template('admin_profile.html', admin=admin)
@app.route('/change_admin_password', methods=['GET', 'POST'])
def change_admin_password():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    if request.method == 'POST':

        current_password = request.form['current_password']
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']

        conn = get_db_connection()

        admin = conn.execute(
            "SELECT * FROM admins WHERE id = ?",
            (session['admin_id'],)
        ).fetchone()

        if not check_password_hash(admin['password'], current_password):
            conn.close()
            flash("Current password is incorrect!", "error")
            return redirect(url_for('change_admin_password'))

        if new_password != confirm_password:
            conn.close()
            flash("New passwords do not match!", "error")
            return redirect(url_for('change_admin_password'))

        if len(new_password) < 8:
            conn.close()
            flash("Password must contain at least 8 characters!", "error")
            return redirect(url_for('change_admin_password'))

        hashed_password = generate_password_hash(new_password)

        conn.execute(
            "UPDATE admins SET password = ? WHERE id = ?",
            (hashed_password, session['admin_id'])
        )

        conn.commit()

        log_admin_activity(
        session['admin_id'],
        "Admin password changed"
        )

        conn.close()

        flash("Password changed successfully!", "success")
        return redirect(url_for('admin_dashboard'))

    return render_template('change_admin_password.html')
@app.route('/admin_activity')
def admin_activity():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    activities = conn.execute("""
        SELECT
            admin_activity.id,
            admin_activity.action,
            admin_activity.activity_time,
            admins.name AS admin_name
        FROM admin_activity
        JOIN admins
        ON admin_activity.admin_id = admins.id
        ORDER BY admin_activity.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        'admin_activity.html',
        activities=activities
    )
@app.route('/delete_admin_activity/<int:activity_id>', methods=['POST'])
def delete_admin_activity(activity_id):

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM admin_activity WHERE id = ?",
        (activity_id,)
    )

    conn.commit()
    conn.close()

    flash("Activity deleted successfully!", "success")

    return redirect(url_for('admin_activity'))
# ==================================
# ADMIN DASHBOARD
# ==================================
@app.route('/admin_dashboard')
def admin_dashboard():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    admin = conn.execute(
        "SELECT id, name, email FROM admins WHERE id = ?",
        (session['admin_id'],)
    ).fetchone()

    total_admin_activities = conn.execute(
        "SELECT COUNT(*) FROM admin_activity"
    ).fetchone()[0]

    total_users = conn.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    total_trips = conn.execute(
        "SELECT COUNT(*) FROM trips"
    ).fetchone()[0]

    total_destinations = conn.execute(
        "SELECT COUNT(*) FROM destinations"
    ).fetchone()[0]

    recent_users = conn.execute("""
        SELECT id, name, email
        FROM users
        ORDER BY id DESC
        LIMIT 5
    """).fetchall()
    recent_trips = conn.execute("""
        SELECT
            trips.id,
            trips.destination,
            trips.start_date,
            trips.end_date,
            trips.budget,
            users.name
        FROM trips
        JOIN users ON trips.user_id = users.id
        ORDER BY trips.id DESC
        LIMIT 5
    """).fetchall()

    notifications = []

    if total_users > 0:
        notifications.append({
            "message": f"Total registered users: {total_users}",
            "type": "Users"
        })

    if total_trips > 0:
        notifications.append({
            "message": f"Total trips created: {total_trips}",
            "type": "Trips"
        })

    if total_admin_activities > 0:
        notifications.append({
            "message": f"Admin activities recorded: {total_admin_activities}",
            "type": "Admin"
        })
    popular_destinations = conn.execute("""
        SELECT destination, COUNT(*) AS total_trips
        FROM trips
        GROUP BY destination
        ORDER BY total_trips DESC
        LIMIT 5
    """).fetchall()
    recent_admin_activities = conn.execute("""
        SELECT
            admin_activity.id,
            admin_activity.action,
            admin_activity.activity_time,
            admins.name AS admin_name
        FROM admin_activity
        JOIN admins
        ON admin_activity.admin_id = admins.id
        ORDER BY admin_activity.id DESC
        LIMIT 5
    """).fetchall()
    recent_users = conn.execute("""
    SELECT id, name, email
    FROM users
    ORDER BY id DESC
    LIMIT 5
""").fetchall()
    recent_trips = conn.execute("""
    SELECT
        trips.id,
        trips.destination,
        trips.start_date,
        trips.end_date,
        trips.budget,
        users.name
    FROM trips
    JOIN users ON trips.user_id = users.id
    ORDER BY trips.id DESC
    LIMIT 5
""").fetchall()
    conn.close()

    return render_template(
    'admin_dashboard.html',
    total_users=total_users,
    total_trips=total_trips,
    total_destinations=total_destinations,
    recent_users=recent_users,
    recent_trips=recent_trips,
    popular_destinations=popular_destinations,
    admin=admin,
    total_admin_activities=total_admin_activities,
    notifications=notifications,
    recent_admin_activities=recent_admin_activities
)
# ==================================
# ADMIN - VIEW USERS
# ==================================

@app.route('/admin_users')
def admin_users():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    users = conn.execute("""
        SELECT id, name, email
        FROM users
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template('admin_users.html', users=users)
@app.route('/admin_export_users')
def admin_export_users():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    users = conn.execute("""
        SELECT id, name, email
        FROM users
        ORDER BY id
    """).fetchall()

    conn.close()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow(["User ID", "Name", "Email"])

    for user in users:
        writer.writerow([
            user['id'],
            user['name'],
            user['email']
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=travelmate_users.csv"
        }
    )
@app.route('/admin_export_trips')
def admin_export_trips():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    trips = conn.execute("""
        SELECT
            trips.id,
            users.name AS user_name,
            trips.destination,
            trips.start_date,
            trips.end_date,
            trips.budget
        FROM trips
        JOIN users ON trips.user_id = users.id
        ORDER BY trips.id
    """).fetchall()

    conn.close()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Trip ID",
        "User Name",
        "Destination",
        "Start Date",
        "End Date",
        "Budget"
    ])

    for trip in trips:
        writer.writerow([
            trip['id'],
            trip['user_name'],
            trip['destination'],
            trip['start_date'],
            trip['end_date'],
            trip['budget']
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=travelmate_trips.csv"
        }
    )
@app.route('/admin_export_activities')
def admin_export_activities():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    activities = conn.execute("""
        SELECT
            admin_activity.id,
            admins.name AS admin_name,
            admin_activity.action,
            admin_activity.activity_time
        FROM admin_activity
        JOIN admins
        ON admin_activity.admin_id = admins.id
        ORDER BY admin_activity.id
    """).fetchall()

    conn.close()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Activity ID",
        "Admin Name",
        "Action",
        "Activity Time"
    ])

    for activity in activities:
        writer.writerow([
            activity['id'],
            activity['admin_name'],
            activity['action'],
            activity['activity_time']
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=travelmate_admin_activities.csv"
        }
    )
# ==================================
# ADMIN - VIEW TRIPS
# ==================================

@app.route('/admin_trips')
def admin_trips():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    trips = conn.execute("""
        SELECT
            trips.id,
            users.name AS user_name,
            trips.destination,
            trips.start_date,
            trips.end_date,
            trips.budget
        FROM trips
        JOIN users ON trips.user_id = users.id
        ORDER BY trips.id DESC
    """).fetchall()

    conn.close()

    return render_template('admin_trips.html', trips=trips)


# ==================================
# ADMIN LOGOUT
# ==================================
@app.route('/admin_logout')
def admin_logout():

    if 'admin_id' in session:
        log_admin_activity(
            session['admin_id'],
            "Admin logged out"
        )

    session.pop('admin_id', None)

    flash("Admin logged out successfully!", "success")

    return redirect(url_for('admin_login'))
#==================================
# ADMIN - MANAGE DESTINATIONS
#==================================

@app.route('/admin_destinations')
def admin_destinations():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    destinations = conn.execute("""
        SELECT * FROM destinations
        ORDER BY name
    """).fetchall()

    conn.close()

    return render_template(
        'admin_destinations.html',
        destinations=destinations
    )


# ==================================
# ADMIN - ADD DESTINATION
# ==================================

@app.route('/admin_add_destination', methods=['GET', 'POST'])
def admin_add_destination():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    if request.method == 'POST':

        slug = request.form.get('slug', '').strip().lower()
        slug = re.sub(r'[^a-z0-9]+', '-', slug).strip('-')

        name = request.form.get('name', '').strip()
        image = request.form.get('image', '').strip()
        description = request.form.get('description', '').strip()
        about = request.form.get('about', '').strip()
        best_time = request.form.get('best_time', '').strip()
        attractions_text = request.form.get('attractions', '').strip()
        tips = request.form.get('tips', '').strip()

        if not all([slug, name, image, description]):
            flash("Please fill in all required fields.")
            return redirect(url_for('admin_add_destination'))

        attractions = [
            item.strip()
            for item in attractions_text.split(',')
            if item.strip()
        ]

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO destinations
                (slug, name, image, description, about,
                 best_time, attractions, tips)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                slug, name, image, description, about,
                best_time, json.dumps(attractions), tips
            ))

            conn.commit()

            flash("Destination added successfully!")
            return redirect(url_for('admin_destinations'))

        except sqlite3.IntegrityError:
            flash("A destination with this URL slug already exists.")

        finally:
            conn.close()

    return render_template('add_destination.html')


# ==================================
# ADMIN - EDIT DESTINATION
# ==================================

@app.route('/admin_edit_destination/<slug>', methods=['GET', 'POST'])
def admin_edit_destination(slug):

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    row = conn.execute("""
        SELECT * FROM destinations
        WHERE slug = ?
    """, (slug,)).fetchone()

    if row is None:
        conn.close()
        flash("Destination not found.")
        return redirect(url_for('admin_destinations'))

    destination = destination_row_to_dict(row)

    if request.method == 'POST':

        name = request.form.get('name', '').strip()
        image = request.form.get('image', '').strip()
        description = request.form.get('description', '').strip()
        about = request.form.get('about', '').strip()
        best_time = request.form.get('best_time', '').strip()
        attractions_text = request.form.get('attractions', '').strip()
        tips = request.form.get('tips', '').strip()

        if not all([name, image, description]):
            conn.close()
            flash("Please fill in all required fields.")
            return redirect(
                url_for('admin_edit_destination', slug=slug)
            )

        attractions = [
            item.strip()
            for item in attractions_text.split(',')
            if item.strip()
        ]

        conn.execute("""
            UPDATE destinations
            SET name = ?, image = ?, description = ?,
                about = ?, best_time = ?, attractions = ?, tips = ?
            WHERE slug = ?
        """, (
            name, image, description, about,
            best_time, json.dumps(attractions), tips, slug
        ))

        conn.commit()
        conn.close()

        flash("Destination updated successfully!")
        return redirect(url_for('admin_destinations'))

    conn.close()

    return render_template(
        'edit_destination.html',
        destination=destination
    )


# ==================================
# ADMIN - DELETE DESTINATION
# ==================================

@app.route('/admin_delete_destination/<slug>', methods=['POST'])
def admin_delete_destination(slug):

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    conn.execute("""
        DELETE FROM favourites
        WHERE destination_slug = ?
    """, (slug,))

    conn.execute("""
        DELETE FROM destinations
        WHERE slug = ?
    """, (slug,))

    conn.commit()
    conn.close()

    flash("Destination deleted successfully!")

    return redirect(url_for('admin_destinations'))
# ==================================
# USER DASHBOARD
# ==================================

@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    return render_template(
        'dashboard.html',
        name=session['user_name']
    )


# ==================================
# MY TRIPS
# ==================================

@app.route('/my_trips')
def my_trips():

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    conn = get_db_connection()

    trips = conn.execute("""
        SELECT * FROM trips
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session['user_id'],)).fetchall()

    conn.close()

    return render_template('my_trips.html', trips=trips)


# ==================================
# ADD TRIP
# ==================================

@app.route('/add_trip', methods=['GET', 'POST'])
def add_trip():

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    if request.method == 'POST':

        destination = request.form['destination']
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        budget = request.form.get('budget') or None

        if end_date < start_date:
            flash("End date cannot be before start date.")
            return redirect(url_for('add_trip'))

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO trips
            (user_id, destination, start_date, end_date, budget)
            VALUES (?, ?, ?, ?, ?)
        """, (
            session['user_id'],
            destination,
            start_date,
            end_date,
            budget
        ))

        conn.commit()
        conn.close()

        flash("Your trip has been saved successfully!")
        return redirect(url_for('my_trips'))

    return render_template('add_trip.html')


# ==================================
# DELETE TRIP
# ==================================

@app.route('/delete_trip/<int:trip_id>', methods=['POST'])
def delete_trip(trip_id):

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    conn = get_db_connection()

    conn.execute("""
        DELETE FROM trips
        WHERE id = ? AND user_id = ?
    """, (trip_id, session['user_id']))

    conn.commit()
    conn.close()

    flash("Trip deleted successfully!")
    return redirect(url_for('my_trips'))


# ==================================
# EDIT TRIP
# ==================================

@app.route('/edit_trip/<int:trip_id>', methods=['GET', 'POST'])
def edit_trip(trip_id):

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    conn = get_db_connection()

    trip = conn.execute("""
        SELECT * FROM trips
        WHERE id = ? AND user_id = ?
    """, (trip_id, session['user_id'])).fetchone()

    if trip is None:
        conn.close()
        flash("Trip not found.")
        return redirect(url_for('my_trips'))

    if request.method == 'POST':

        destination = request.form['destination'].strip()
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        budget = request.form.get('budget') or None

        if not destination or end_date < start_date:
            conn.close()
            flash("Please enter valid trip details and dates.")
            return redirect(url_for('edit_trip', trip_id=trip_id))

        if budget is not None:
            try:
                budget = float(budget)

                if budget < 0:
                    raise ValueError

            except ValueError:
                conn.close()
                flash("Please enter a valid budget.")
                return redirect(url_for('edit_trip', trip_id=trip_id))

        conn.execute("""
            UPDATE trips
            SET destination = ?,
                start_date = ?,
                end_date = ?,
                budget = ?
            WHERE id = ? AND user_id = ?
        """, (
            destination,
            start_date,
            end_date,
            budget,
            trip_id,
            session['user_id']
        ))

        conn.commit()
        conn.close()

        flash("Trip updated successfully!")
        return redirect(url_for('my_trips'))

    conn.close()

    return render_template('edit_trip.html', trip=trip)
# ==================================
# ADD FAVOURITE
# ==================================

@app.route('/add_favourite/<slug>')
def add_favourite(slug):

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    conn = get_db_connection()

    destination = conn.execute("""
        SELECT slug FROM destinations
        WHERE slug = ?
    """, (slug,)).fetchone()

    if not destination:
        conn.close()
        flash("Destination not found.")
        return redirect(url_for('destinations'))

    try:
        conn.execute("""
            INSERT OR IGNORE INTO favourites
            (user_id, destination_slug)
            VALUES (?, ?)
        """, (session['user_id'], slug))

        conn.commit()
        flash("Destination added to favourites!")

    finally:
        conn.close()

    return redirect(url_for('destination_details', slug=slug))


# ==================================
# REMOVE FAVOURITE
# ==================================

@app.route('/remove_favourite/<slug>', methods=['POST'])
def remove_favourite(slug):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    conn.execute("""
        DELETE FROM favourites
        WHERE user_id = ? AND destination_slug = ?
    """, (session['user_id'], slug))

    conn.commit()
    conn.close()

    flash("Destination removed from favourites!")

    return redirect(url_for('my_favourites'))


# ==================================
# MY FAVOURITES
# ==================================

@app.route('/my_favourites')
def my_favourites():

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    conn = get_db_connection()

    saved = conn.execute("""
        SELECT destinations.slug,
               destinations.name,
               destinations.image,
               destinations.description
        FROM favourites
        JOIN destinations
        ON favourites.destination_slug = destinations.slug
        WHERE favourites.user_id = ?
    """, (session['user_id'],)).fetchall()

    conn.close()

    favourites = [dict(item) for item in saved]

    return render_template(
        'my_favourites.html',
        favourites=favourites
    )


# ==================================
# USER LOGOUT
# ==================================

@app.route('/logout')
def logout():

    session.clear()

    flash("You have logged out successfully.")

    return redirect(url_for('login'))
# ==================================
# TRAVEL ITINERARY
# ==================================

@app.route('/itinerary', methods=['GET', 'POST'])
def itinerary():

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    conn = get_db_connection()

    if request.method == 'POST':

        trip_id = request.form.get('trip_id')
        day_number = request.form.get('day_number')
        place = request.form.get('place', '').strip()
        activity = request.form.get('activity', '').strip()
        notes = request.form.get('notes', '').strip()

        trip = conn.execute("""
            SELECT id FROM trips
            WHERE id = ? AND user_id = ?
        """, (trip_id, session['user_id'])).fetchone()

        if not trip or not day_number or not place:
            conn.close()
            flash("Please enter valid itinerary details.")
            return redirect(url_for('itinerary'))

        try:
            day_number = int(day_number)

            if day_number < 1:
                raise ValueError

        except ValueError:
            conn.close()
            flash("Please enter a valid day number.")
            return redirect(url_for('itinerary'))

        conn.execute("""
            INSERT INTO itineraries
            (user_id, trip_id, day_number, place, activity, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session['user_id'],
            trip_id,
            day_number,
            place,
            activity,
            notes
        ))

        conn.commit()
        conn.close()

        flash("Activity added successfully!")
        return redirect(url_for('itinerary'))

    trips = conn.execute("""
        SELECT * FROM trips
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session['user_id'],)).fetchall()

    itinerary_items = conn.execute("""
        SELECT itineraries.*, trips.destination
        FROM itineraries
        JOIN trips ON itineraries.trip_id = trips.id
        WHERE itineraries.user_id = ?
        ORDER BY itineraries.trip_id, itineraries.day_number
    """, (session['user_id'],)).fetchall()

    conn.close()

    return render_template(
        'itinerary.html',
        trips=trips,
        itinerary=itinerary_items
    )


# ==================================
# DELETE ITINERARY ACTIVITY
# ==================================

@app.route('/delete_activity/<int:activity_id>', methods=['POST'])
def delete_activity(activity_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    conn.execute("""
        DELETE FROM itineraries
        WHERE id = ? AND user_id = ?
    """, (activity_id, session['user_id']))

    conn.commit()
    conn.close()

    flash("Activity deleted successfully!")

    return redirect(url_for('itinerary'))


# ==================================
# TRAVEL BUDGET PLANNER
# ==================================

@app.route('/budget', methods=['GET', 'POST'])
def budget():

    if 'user_id' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    conn = get_db_connection()

    if request.method == 'POST':

        trip_id = request.form.get('trip_id')
        category = request.form.get('category')
        description = request.form.get('description', '').strip()
        amount = request.form.get('amount')
        expense_date = request.form.get('expense_date')

        trip = conn.execute("""
            SELECT id FROM trips
            WHERE id = ? AND user_id = ?
        """, (trip_id, session['user_id'])).fetchone()

        try:
            amount = float(amount)

            if amount <= 0:
                raise ValueError

        except (ValueError, TypeError):
            conn.close()
            flash("Please enter a valid amount.")
            return redirect(url_for('budget'))

        if not trip or not category:
            conn.close()
            flash("Please select a valid trip and category.")
            return redirect(url_for('budget'))

        conn.execute("""
            INSERT INTO expenses
            (user_id, trip_id, category, description, amount, expense_date)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session['user_id'],
            trip_id,
            category,
            description,
            amount,
            expense_date
        ))

        conn.commit()
        conn.close()

        flash("Expense saved successfully!")
        return redirect(url_for('budget'))

    trips = conn.execute("""
        SELECT * FROM trips
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session['user_id'],)).fetchall()

    expenses = conn.execute("""
        SELECT expenses.*, trips.destination
        FROM expenses
        JOIN trips ON expenses.trip_id = trips.id
        WHERE expenses.user_id = ?
        ORDER BY expenses.id DESC
    """, (session['user_id'],)).fetchall()

    total_expenses = sum(
        expense['amount'] for expense in expenses
    )

    conn.close()

    return render_template(
        'budget.html',
        trips=trips,
        expenses=expenses,
        total_expenses=total_expenses
    )


# ==================================
# DELETE EXPENSE
# ==================================

@app.route('/delete_expense/<int:expense_id>', methods=['POST'])
def delete_expense(expense_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    conn.execute("""
        DELETE FROM expenses
        WHERE id = ? AND user_id = ?
    """, (expense_id, session['user_id']))

    conn.commit()
    conn.close()

    flash("Expense deleted successfully!")

    return redirect(url_for('budget'))


# ==================================
# RUN APPLICATION
# ==================================

if __name__ == '__main__':
    app.run(debug=False)