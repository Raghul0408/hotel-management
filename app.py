import os
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from data_store import DataStore
from utils import send_confirmation_email, send_confirmation_sms, generate_booking_id
# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)# Initialize Flask app
# Set a secret key for session management
# This should be kept secret in production environments
app.secret_key = os.environ.get("SESSION_SECRET", "hotel-booking-secret-key-2025")

data_store = DataStore()
# Initialize the data store
@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')
#   This is the main entry point of the application
@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user_type = request.form.get('user_type', 'customer')
        
        user = data_store.authenticate_user(email, password, user_type)
        if user:
            session['user_id'] = user['id']
            session['user_type'] = user['type']
            session['user_name'] = user['name']
            # Set session variables for user ID, type, and name
            if user_type == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user_type == 'staff':
                return redirect(url_for('staff_dashboard'))
            else:
                return redirect(url_for('customer_dashboard'))
        else:
            flash('Invalid credentials', 'error')
    
    return render_template('login.html')
#   This route handles user login, authenticating based on email and password
@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration (customers only)"""
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        phone = request.form['phone']
        # Validate input data
        if data_store.get_user_by_email(email, 'customer'):
            flash('Email already registered', 'error')
        else:
            user_id = data_store.create_user(name, email, password, phone, 'customer')
            session['user_id'] = user_id
            session['user_type'] = 'customer'
            session['user_name'] = name
            flash('Registration successful!', 'success')
            return redirect(url_for('customer_dashboard'))
    
    return render_template('register.html')
#   This route handles user registration for customers, creating a new user in the data store
@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def customer_dashboard():
    """Customer dashboard"""
    if 'user_id' not in session or session.get('user_type') != 'customer':
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    bookings = data_store.get_user_bookings(user_id)
    return render_template('dashboard.html', bookings=bookings)

@app.route('/rooms')
def view_rooms():
    """View available rooms"""
    checkin_date = request.args.get('checkin')
    checkout_date = request.args.get('checkout')
    
    if checkin_date and checkout_date:
        available_rooms = data_store.get_available_rooms(checkin_date, checkout_date)
    else:
        available_rooms = data_store.get_all_rooms()
    
    return render_template('rooms.html', 
                         rooms=available_rooms, 
                         checkin_date=checkin_date, 
                         checkout_date=checkout_date)

@app.route('/book/<int:room_id>')
def book_room(room_id):
    """Book a room"""
    if 'user_id' not in session or session.get('user_type') != 'customer':
        return redirect(url_for('login'))
    
    checkin_date = request.args.get('checkin')
    checkout_date = request.args.get('checkout')
    
    if not checkin_date or not checkout_date:
        flash('Please select check-in and check-out dates', 'error')
        return redirect(url_for('view_rooms'))
    
    room = data_store.get_room(room_id)
    if not room:
        flash('Room not found', 'error')
        return redirect(url_for('view_rooms'))
    
    checkin = datetime.strptime(checkin_date, '%Y-%m-%d')
    checkout = datetime.strptime(checkout_date, '%Y-%m-%d')
    nights = (checkout - checkin).days
    
    discount = data_store.get_active_discount()
    total_price = room['price'] * nights
    if discount:
        total_price = total_price * (1 - discount['percentage'] / 100)
    
    return render_template('booking.html', 
                         room=room, 
                         checkin_date=checkin_date,
                         checkout_date=checkout_date,
                         nights=nights,
                         total_price=total_price,
                         discount=discount)

@app.route('/confirm_booking', methods=['POST'])
def confirm_booking():
    """Confirm booking"""
    if 'user_id' not in session or session.get('user_type') != 'customer':
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    room_id = int(request.form['room_id'])
    checkin_date = request.form['checkin_date']
    checkout_date = request.form['checkout_date']
    total_price = float(request.form['total_price'])
    
    booking_id = data_store.create_booking(user_id, room_id, checkin_date, checkout_date, total_price)
    
    user = data_store.get_user(user_id)
    room = data_store.get_room(room_id)
    
    send_confirmation_email(user['email'], booking_id, room['name'], checkin_date, checkout_date)
    send_confirmation_sms(user['phone'], booking_id)
    
    flash('Booking confirmed! Confirmation sent via email and SMS.', 'success')
    return render_template('booking_confirmation.html', 
                         booking_id=booking_id,
                         room=room,
                         checkin_date=checkin_date,
                         checkout_date=checkout_date,
                         total_price=total_price)

@app.route('/admin/dashboard')
def admin_dashboard():
    """Admin dashboard"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    stats = data_store.get_admin_stats()
    return render_template('admin/dashboard.html', stats=stats)

@app.route('/admin/daily_bookings')
def admin_daily_bookings():
    """View daily bookings"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    bookings = data_store.get_bookings_by_date(date)
    return render_template('admin/daily_bookings.html', bookings=bookings, date=date)

@app.route('/admin/rooms', methods=['GET', 'POST'])
def admin_rooms():
    """Manage rooms"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        action = request.form['action']
        
        if action == 'add':
            name = request.form['name']
            room_type = request.form['type']
            capacity = int(request.form['capacity'])
            price = float(request.form['price'])
            description = request.form['description']
            image_url = request.form.get('image_url', '')
            
            data_store.add_room(name, room_type, capacity, price, description, image_url)
            flash('Room added successfully!', 'success')
        
        elif action == 'update_status':
            room_id = int(request.form['room_id'])
            status = request.form['status']
            data_store.update_room_status(room_id, status)
            flash('Room status updated!', 'success')
    
    rooms = data_store.get_all_rooms()
    return render_template('admin/rooms_management.html', rooms=rooms)

@app.route('/admin/reports')
def admin_reports():
    """Generate reports"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    report = data_store.generate_income_report(month)
    return render_template('admin/reports.html', report=report, month=month)

@app.route('/admin/discounts', methods=['GET', 'POST'])
def admin_discounts():
    """Manage discounts"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        name = request.form['name']
        percentage = float(request.form['percentage'])
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        
        data_store.create_discount(name, percentage, start_date, end_date)
        flash('Discount created successfully!', 'success')
    
    discounts = data_store.get_all_discounts()
    today = datetime.now().strftime('%Y-%m-%d')
    return render_template('admin/discounts.html', discounts=discounts, today=today)

@app.route('/staff/dashboard')
def staff_dashboard():
    """Staff dashboard"""
    if 'user_id' not in session or session.get('user_type') != 'staff':
        return redirect(url_for('login'))
    
    today_bookings = data_store.get_bookings_by_date(datetime.now().strftime('%Y-%m-%d'))
    return render_template('staff/dashboard.html', bookings=today_bookings)

@app.route('/staff/room_status', methods=['GET', 'POST'])
def staff_room_status():
    """Update room cleaning status"""
    if 'user_id' not in session or session.get('user_type') != 'staff':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        room_id = int(request.form['room_id'])
        cleaning_status = request.form['cleaning_status']
        
        data_store.update_room_cleaning_status(room_id, cleaning_status)
        flash('Room status updated!', 'success')
    
    rooms = data_store.get_all_rooms()
    return render_template('staff/room_status.html', rooms=rooms)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
