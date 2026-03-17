from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector

app = Flask(__name__)
app.secret_key = "escape_room_secret"

# Σύνδεση με τη Βάση Δεδομένων
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="1234", 
        database="escape_room_db"
    )

@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Επιβεβαιωμένο από dbdump.sql: Ο πίνακας λέγεται 'room' (μικρά)
    cursor.execute("SELECT * FROM room")
    rooms = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('index.html', rooms=rooms)

@app.route('/book', methods=['GET', 'POST'])
def booking():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        user_id = request.form['user_id']
        room_id = request.form['room_id']
        
        # Η HTML στέλνει 'YYYY-MM-DDTHH:MM', η MySQL θέλει κενό αντί για T
        date_time = request.form['date_time'].replace('T', ' ')
        
        try:
            # Επιβεβαιωμένο: πίνακας 'booking', πεδία user_id, room_id, start_time, booking_status
            query = "INSERT INTO booking (user_id, room_id, start_time, booking_status) VALUES (%s, %s, %s, 'confirmed')"
            cursor.execute(query, (user_id, room_id, date_time))
            conn.commit()
            
            # Δημιουργία και της αντίστοιχης εγγραφής Payment (Unpaid) όπως φαίνεται στη λογική της βάσης
            # Παίρνουμε το ID της κράτησης που μόλις φτιάξαμε
            booking_id = cursor.lastrowid
            query_pay = "INSERT INTO payment (booking_id, amount, payment_status) VALUES (%s, 0, 'Unpaid')"
            cursor.execute(query_pay, (booking_id,))
            conn.commit()

            flash("Η κράτηση καταχωρήθηκε επιτυχώς!", "success")
            return redirect(url_for('index'))
        except Exception as e:
            conn.rollback()
            flash(f"Σφάλμα: {e}", "danger")
    
    # Dropdown menu για τα δωμάτια
    cursor.execute("SELECT room_id, room_name FROM room")
    rooms = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('booking.html', rooms=rooms)

@app.route('/admin')
def admin():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Συνολικά Έσοδα (Πίνακας 'payment')
    cursor.execute("SELECT SUM(amount) AS total FROM payment WHERE payment_status = 'Paid'")
    revenue = cursor.fetchone()
    
    # 2. Πρόγραμμα (View 'schedule_view')
    # Επιβεβαιωμένο από dbdump.sql: start_time, room_name, booking_status, username
    try:
        cursor.execute("SELECT * FROM schedule_view ORDER BY start_time DESC")
        schedules = cursor.fetchall()
    except Exception as e:
        schedules = []
        flash(f"Το View δεν φορτώθηκε: {e}", "danger")

    # 3. Leaderboard (View 'leaderboard_view') - Bonus εμφάνιση
    try:
        cursor.execute("SELECT * FROM leaderboard_view LIMIT 5")
        leaderboard = cursor.fetchall()
    except:
        leaderboard = []
    
    cursor.close()
    conn.close()
    return render_template('admin.html', revenue=revenue, schedules=schedules, leaderboard=leaderboard)

if __name__ == '__main__':
    app.run(debug=True)