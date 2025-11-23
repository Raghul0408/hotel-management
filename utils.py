import logging
from datetime import datetime

def send_confirmation_email(email, booking_id, room_name, checkin_date, checkout_date):
    """Mock email confirmation service"""
    logging.info(f"MOCK EMAIL SENT TO: {email}")
    logging.info(f"Subject: Hotel Booking Confirmation - {booking_id}")
    logging.info(f"Content: Your booking for {room_name} from {checkin_date} to {checkout_date} is confirmed.")
    logging.info(f"Booking ID: {booking_id}")
    return True

def send_confirmation_sms(phone, booking_id):
    """Mock SMS confirmation service"""
    logging.info(f"MOCK SMS SENT TO: {phone}")
    logging.info(f"Message: Your hotel booking {booking_id} is confirmed. Thank you for choosing our hotel!")
    return True

def generate_booking_id():
    """Generate a unique booking ID"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"HTL{timestamp}"

def format_currency(amount):
    """Format amount as currency"""
    return f"${amount:.2f}"

def calculate_nights(checkin_date, checkout_date):
    """Calculate number of nights between dates"""
    checkin = datetime.strptime(checkin_date, '%Y-%m-%d')
    checkout = datetime.strptime(checkout_date, '%Y-%m-%d')
    return (checkout - checkin).days
