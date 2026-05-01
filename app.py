from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import smtplib
import sqlite3
import hashlib
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, date

app = Flask(__name__)
app.secret_key = "veer_restaurant_secret_2025"

TOTAL_TABLES = 10

ROOM_TYPES = {
    'single':         {"name": "Single Room",         "emoji": "🛏️",  "price": 2000, "total": 7, "desc": "Comfortable single bed room with all basic amenities"},
    'double':         {"name": "Double Room",          "emoji": "🛏️🛏️", "price": 3500, "total": 7, "desc": "Spacious double bed room perfect for couples"},
    'special_single': {"name": "Special Single Room",  "emoji": "⭐",  "price": 3000, "total": 7, "desc": "Premium single room with extra facilities"},
    'special_double': {"name": "Special Double Room",  "emoji": "👑",  "price": 5000, "total": 7, "desc": "Luxury double room with premium amenities"},
}

def init_db():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            date TEXT,
            time TEXT,
            table_no INTEGER,
            order_type TEXT DEFAULT 'dine-in',
            pre_order_items TEXT DEFAULT '',
            pre_order_total INTEGER DEFAULT 0
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS room_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            room_type TEXT,
            check_in TEXT,
            check_out TEXT,
            nights INTEGER,
            total_price INTEGER,
            status TEXT DEFAULT 'Confirmed',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            address TEXT,
            items TEXT,
            total INTEGER,
            status TEXT DEFAULT 'Pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS revenue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_name TEXT,
            amount INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            rating INTEGER,
            comment TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    ''')
    password_hash = hashlib.sha256("admin123".encode()).hexdigest()
    cur.execute("INSERT OR IGNORE INTO admin_users (username, password) VALUES (?, ?)",
                ("admin", password_hash))
    conn.commit()
    conn.close()

init_db()

def auto_delete_expired_bookings():
    try:
        now = datetime.now()
        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute("SELECT * FROM bookings")
        all_bookings = cur.fetchall()
        for booking in all_bookings:
            try:
                booking_dt = datetime.strptime(f"{booking[3]} {booking[4]}", '%Y-%m-%d %H:%M')
                if (now - booking_dt).total_seconds() / 60 >= 60:
                    cur.execute("DELETE FROM bookings WHERE id=?", (booking[0],))
            except:
                pass
        conn.commit()
        conn.close()
    except:
        pass

scheduler = BackgroundScheduler()
scheduler.add_job(auto_delete_expired_bookings, 'interval', minutes=1)
scheduler.start()

TABLES_INFO = {
    1:  {"name": "Table 1",  "capacity": 2,  "view": "Window View",   "emoji": "🪟", "desc": "Romantic window seat for 2"},
    2:  {"name": "Table 2",  "capacity": 4,  "view": "Garden View",   "emoji": "🌿", "desc": "Beautiful garden view for family"},
    3:  {"name": "Table 3",  "capacity": 6,  "view": "Indoor",        "emoji": "🏮", "desc": "Cozy indoor setting for 6"},
    4:  {"name": "Table 4",  "capacity": 2,  "view": "Corner Seat",   "emoji": "💑", "desc": "Private corner for couples"},
    5:  {"name": "Table 5",  "capacity": 8,  "view": "Hall View",     "emoji": "🎉", "desc": "Large table for big gatherings"},
    6:  {"name": "Table 6",  "capacity": 4,  "view": "Outdoor",       "emoji": "🌙", "desc": "Fresh air outdoor dining"},
    7:  {"name": "Table 7",  "capacity": 6,  "view": "VIP Section",   "emoji": "👑", "desc": "Premium VIP section"},
    8:  {"name": "Table 8",  "capacity": 2,  "view": "Fountain View", "emoji": "⛲", "desc": "Lovely fountain view seat"},
    9:  {"name": "Table 9",  "capacity": 10, "view": "Party Hall",    "emoji": "🎊", "desc": "Perfect for events & parties"},
    10: {"name": "Table 10", "capacity": 4,  "view": "Main Hall",     "emoji": "🍽️", "desc": "Central main hall seating"},
}

ADMIN_EMAIL = "adeeeb.dev@gmail.com"
SENDER_EMAIL = "adeeeb.dev@gmail.com"
SENDER_PASSWORD = "chqz trvl wjnn fvnq"

def send_email(to_email, subject, body):
    try:
        message = f"Subject: {subject}\n\n{body}"
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, to_email, message.encode('utf-8'))
        server.quit()
    except:
        pass

def send_admin_alert(subject, body):
    send_email(ADMIN_EMAIL, subject, body)

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

# ─── Public Routes ────────────────────────────────────────
@app.route('/')
def home():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("SELECT * FROM reviews ORDER BY id DESC LIMIT 6")
    reviews = cur.fetchall()
    conn.close()
    return render_template("index.html", reviews=reviews)

@app.route('/menu')
def menu():
    return render_template("menu.html")

@app.route('/rooms')
def rooms():
    return render_template("rooms.html", room_types=ROOM_TYPES)

@app.route('/check_rooms', methods=['POST'])
def check_rooms():
    check_in = request.form.get('check_in')
    check_out = request.form.get('check_out')
    room_type = request.form.get('room_type')

    check_in_dt = datetime.strptime(check_in, '%Y-%m-%d').date()
    check_out_dt = datetime.strptime(check_out, '%Y-%m-%d').date()
    nights = (check_out_dt - check_in_dt).days

    if nights <= 0:
        return jsonify({"error": "Check-out must be after check-in", "available": 0, "nights": 0, "total": 0})

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM room_bookings
        WHERE room_type=?
        AND status != 'Cancelled'
        AND NOT (check_out <= ? OR check_in >= ?)
    """, (room_type, check_in, check_out))
    booked_count = cur.fetchone()[0]
    conn.close()

    total_rooms = ROOM_TYPES[room_type]['total']
    available = total_rooms - booked_count
    price_per_night = ROOM_TYPES[room_type]['price']
    total_price = price_per_night * nights

    return jsonify({
        "available": available,
        "nights": nights,
        "price_per_night": price_per_night,
        "total": total_price,
        "room_name": ROOM_TYPES[room_type]['name']
    })

@app.route('/book_room', methods=['POST'])
def book_room():
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    room_type = request.form['room_type']
    check_in = request.form['check_in']
    check_out = request.form['check_out']

    check_in_dt = datetime.strptime(check_in, '%Y-%m-%d').date()
    check_out_dt = datetime.strptime(check_out, '%Y-%m-%d').date()
    nights = (check_out_dt - check_in_dt).days
    price_per_night = ROOM_TYPES[room_type]['price']
    total_price = price_per_night * nights
    room_info = ROOM_TYPES[room_type]

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM room_bookings
        WHERE room_type=?
        AND status != 'Cancelled'
        AND NOT (check_out <= ? OR check_in >= ?)
    """, (room_type, check_in, check_out))
    booked_count = cur.fetchone()[0]

    if booked_count >= ROOM_TYPES[room_type]['total']:
        conn.close()
        return render_template("error.html")

    cur.execute("""INSERT INTO room_bookings
        (name, email, phone, room_type, check_in, check_out, nights, total_price)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (name, email, phone, room_type, check_in, check_out, nights, total_price))
    conn.commit()
    conn.close()

    send_email(email, "Room Booking Confirmed - Veer Restaurant & Hotel",
        f"""Hello {name},

Your room has been booked!

Room Type: {room_info['name']}
Check-in: {check_in}
Check-out: {check_out}
Nights: {nights}
Price per night: Rs {price_per_night}
Total Amount: Rs {total_price}

We look forward to welcoming you!

Veer Restaurant & Hotel
Vehari, near Peer Murad
Phone: 03261412699""")

    send_admin_alert("NEW ROOM BOOKING - Veer Hotel",
        f"""New room booking!

Guest: {name}
Email: {email}
Phone: {phone}
Room: {room_info['name']}
Check-in: {check_in}
Check-out: {check_out}
Nights: {nights}
Total: Rs {total_price}""")

    return render_template("room_confirm.html",
        name=name, email=email, phone=phone,
        room_info=room_info, room_type=room_type,
        check_in=check_in, check_out=check_out,
        nights=nights, total_price=total_price)

@app.route('/check_tables', methods=['POST'])
def check_tables():
    date = request.form.get('date')
    time = request.form.get('time')
    req_h, req_m = map(int, time.split(':'))
    req_minutes = req_h * 60 + req_m
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("SELECT table_no, time FROM bookings WHERE date=?", (date,))
    all_bookings = cur.fetchall()
    conn.close()
    booked_tables = []
    for (table_no, booked_time) in all_bookings:
        b_h, b_m = map(int, booked_time.split(':'))
        b_minutes = b_h * 60 + b_m
        if abs(req_minutes - b_minutes) < 120:
            booked_tables.append(table_no)
    available = []
    for i in range(1, TOTAL_TABLES + 1):
        info = TABLES_INFO[i]
        available.append({
            "table_no": i,
            "name": info["name"],
            "capacity": info["capacity"],
            "view": info["view"],
            "emoji": info["emoji"],
            "desc": info["desc"],
            "booked": i in booked_tables
        })
    return jsonify(available)

@app.route('/book', methods=['GET', 'POST'])
def book():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        date = request.form['date']
        time = request.form['time']
        table_no = int(request.form['table_no'])
        order_type = request.form.get('order_type', 'dine-in')
        pre_order_items = request.form.get('pre_order_items', '')
        pre_order_total = request.form.get('pre_order_total', 0)
        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute("SELECT id FROM bookings WHERE date=? AND time=? AND table_no=?", (date, time, table_no))
        if cur.fetchone():
            conn.close()
            return render_template("error.html")
        cur.execute("""INSERT INTO bookings
            (name, email, date, time, table_no, order_type, pre_order_items, pre_order_total)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (name, email, date, time, table_no, order_type, pre_order_items, pre_order_total))
        conn.commit()
        conn.close()
        table_info = TABLES_INFO[table_no]
        if order_type == 'pre-order':
            customer_body = f"Hello {name},\n\nTable booked with Pre-Order!\n\nTable: {table_info['name']}\nDate: {date}\nTime: {time}\nItems: {pre_order_items}\nTotal: Rs {pre_order_total}\n\nVeer Restaurant\nVehari\nPhone: 03261412699"
            admin_body = f"NEW PRE-ORDER!\n\nGuest: {name}\nTable: {table_info['name']}\nDate: {date}\nTime: {time}\nItems: {pre_order_items}\nTotal: Rs {pre_order_total}\n\nPREPARE FOOD BEFORE GUEST ARRIVES!"
        else:
            customer_body = f"Hello {name},\n\nTable booked!\n\nTable: {table_info['name']}\nDate: {date}\nTime: {time}\n\nVeer Restaurant\nVehari\nPhone: 03261412699"
            admin_body = f"NEW BOOKING!\n\nGuest: {name}\nTable: {table_info['name']}\nDate: {date}\nTime: {time}\nType: Dine-in"
        send_email(email, "Booking Confirmed - Veer Restaurant", customer_body)
        send_admin_alert("NEW BOOKING - Veer Restaurant", admin_body)
        return render_template("confirm.html",
            name=name, email=email, date=date, time=time,
            table_no=table_no, table_info=table_info,
            order_type=order_type,
            pre_order_items=pre_order_items,
            pre_order_total=pre_order_total)
    return render_template("book.html")

@app.route('/cancel', methods=['GET', 'POST'])
def cancel():
    message = None
    error = None
    if request.method == 'POST':
        email = request.form['email']
        date = request.form['date']
        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute("SELECT * FROM bookings WHERE email=? AND date=?", (email, date))
        booking = cur.fetchone()
        if booking:
            cur.execute("DELETE FROM bookings WHERE email=? AND date=?", (email, date))
            conn.commit()
            conn.close()
            send_email(email, "Booking Cancelled - Veer Restaurant",
                f"Hello {booking[1]},\n\nYour booking for {date} cancelled.\n\nVeer Restaurant\nVehari\nPhone: 03261412699")
            message = f"Booking for {date} successfully cancelled!"
        else:
            conn.close()
            error = "No booking found with this email and date."
    return render_template("cancel.html", message=message, error=error)

@app.route('/reviews', methods=['GET', 'POST'])
def reviews():
    if request.method == 'POST':
        name = request.form['name']
        rating = request.form['rating']
        comment = request.form['comment']
        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute("INSERT INTO reviews (name, rating, comment) VALUES (?, ?, ?)", (name, rating, comment))
        conn.commit()
        conn.close()
        send_admin_alert("NEW REVIEW", f"Customer: {name}\nRating: {rating}/5\nComment: {comment}")
        return redirect(url_for('reviews'))
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("SELECT * FROM reviews ORDER BY id DESC")
    all_reviews = cur.fetchall()
    conn.close()
    return render_template("reviews.html", reviews=all_reviews)

@app.route('/order', methods=['GET', 'POST'])
def order():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        address = request.form['address']
        items = request.form['items']
        total = request.form['total']
        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute("INSERT INTO orders (name, email, phone, address, items, total) VALUES (?, ?, ?, ?, ?, ?)",
                    (name, email, phone, address, items, total))
        conn.commit()
        conn.close()
        send_email(email, "Order Confirmed - Veer Restaurant",
            f"Hello {name},\n\nOrder placed!\n\nItems: {items}\nTotal: Rs {total}\nAddress: {address}\n\nVeer Restaurant\nVehari\nPhone: 03261412699")
        send_admin_alert("NEW ORDER", f"Customer: {name}\nPhone: {phone}\nItems: {items}\nTotal: Rs {total}\nAddress: {address}")
        return render_template("order_confirm.html", name=name, email=email,
                               items=items, total=total, address=address)
    return render_template("menu.html")

@app.route('/about')
def about():
    return render_template("about.html")

@app.route('/contact')
def contact():
    return render_template("contact.html")

@app.route('/offers')
def offers():
    return render_template("offers.html")

@app.route('/gallery')
def gallery():
    return render_template("gallery.html")

# ─── Admin Routes ─────────────────────────────────────────
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute("SELECT * FROM admin_users WHERE username=? AND password=?", (username, password_hash))
        user = cur.fetchone()
        conn.close()
        if user:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return redirect(url_for('admin'))
        else:
            error = "Invalid username or password!"
    return render_template("admin_login.html", error=error)

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('admin_login'))

@app.route('/admin')
@admin_required
def admin():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("SELECT * FROM bookings ORDER BY id DESC")
    bookings = cur.fetchall()
    cur.execute("SELECT * FROM orders ORDER BY id DESC")
    orders = cur.fetchall()
    cur.execute("SELECT * FROM reviews ORDER BY id DESC")
    reviews = cur.fetchall()
    cur.execute("SELECT * FROM room_bookings ORDER BY id DESC")
    room_bookings = cur.fetchall()
    cur.execute("SELECT COUNT(*) FROM bookings")
    total_bookings = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM orders")
    total_orders = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM room_bookings WHERE status='Confirmed'")
    total_room_bookings = cur.fetchone()[0]
    cur.execute("SELECT SUM(amount) FROM revenue")
    delivered_revenue = cur.fetchone()[0] or 0
    cur.execute("SELECT SUM(total) FROM orders")
    pending_revenue = cur.fetchone()[0] or 0
    cur.execute("SELECT SUM(total_price) FROM room_bookings WHERE status='Confirmed'")
    room_revenue = cur.fetchone()[0] or 0
    total_revenue = delivered_revenue + pending_revenue + room_revenue
    cur.execute("SELECT COUNT(*) FROM reviews")
    total_reviews = cur.fetchone()[0]
    cur.execute("""
        SELECT DATE(created_at), COUNT(*), SUM(amount)
        FROM revenue WHERE created_at >= DATE('now', '-7 days')
        GROUP BY DATE(created_at) ORDER BY DATE(created_at)
    """)
    daily_data = cur.fetchall()
    cur.execute("SELECT items FROM orders")
    all_items = cur.fetchall()
    conn.close()
    item_count = {}
    for (items_str,) in all_items:
        if items_str:
            for item in items_str.split(','):
                name = item.strip().split(' x')[0].strip()
                item_count[name] = item_count.get(name, 0) + 1
    top_items = sorted(item_count.items(), key=lambda x: x[1], reverse=True)[:5]
    return render_template("admin.html",
        bookings=bookings, orders=orders, reviews=reviews,
        room_bookings=room_bookings,
        total_bookings=total_bookings, total_orders=total_orders,
        total_room_bookings=total_room_bookings,
        total_revenue=total_revenue, total_reviews=total_reviews,
        daily_data=daily_data, top_items=top_items,
        room_types=ROOM_TYPES)

@app.route('/admin/delete_booking/<int:id>')
@admin_required
def delete_booking(id):
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("DELETE FROM bookings WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/delete_room_booking/<int:id>')
@admin_required
def delete_room_booking(id):
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("UPDATE room_bookings SET status='Cancelled' WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/update_order/<int:id>/<status>')
@admin_required
def update_order(id, status):
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("SELECT email, name, items, total FROM orders WHERE id=?", (id,))
    order_data = cur.fetchone()
    if status == 'Delivered':
        if order_data:
            cur.execute("INSERT INTO revenue (order_name, amount) VALUES (?, ?)",
                        (order_data[1], order_data[3]))
            send_email(order_data[0], "Order Delivered - Veer Restaurant",
                f"Hello {order_data[1]},\n\nOrder delivered!\n\nItems: {order_data[2]}\nTotal: Rs {order_data[3]}\n\nThank you!\nVeer Restaurant")
        cur.execute("DELETE FROM orders WHERE id=?", (id,))
    else:
        if order_data:
            send_email(order_data[0], "Order Update - Veer Restaurant",
                f"Hello {order_data[1]},\n\nOrder status: {status}\n\nVeer Restaurant")
        cur.execute("UPDATE orders SET status=? WHERE id=?", (status, id))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/delete_order/<int:id>')
@admin_required
def delete_order(id):
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("DELETE FROM orders WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/delete_review/<int:id>')
@admin_required
def delete_review(id):
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("DELETE FROM reviews WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

if __name__ == "__main__":
    app.run(debug=True)