from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import uuid

class DataStore:
    """In-memory data storage for the hotel booking system"""
    
    def __init__(self):
        self.users = {}
        self.rooms = {}
        self.bookings = {}
        self.discounts = {}
        
        self.next_user_id = 1
        self.next_room_id = 1
        self.next_booking_id = 1
        self.next_discount_id = 1
        
        self._initialize_sample_data()
    
    def _initialize_sample_data(self):
        """Initialize with sample rooms and admin user"""
        admin_id = self.create_user("Admin User", "admin@hotel.com", "admin123", "1234567890", "admin")
        
        staff_id = self.create_user("Hotel Staff", "staff@hotel.com", "staff123", "1234567891", "staff")
        
        self.add_room("Deluxe Single", "Single", 1, 150.00, "Comfortable single room with city view", 
                     "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80")
        self.add_room("Deluxe Double", "Double", 2, 200.00, "Spacious double room with queen bed",
                     "https://images.unsplash.com/photo-1618773928121-c32242e63f39?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80")
        self.add_room("Family Suite", "Suite", 4, 350.00, "Large suite perfect for families",
                     "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80")
        self.add_room("Executive Suite", "Suite", 2, 500.00, "Luxury suite with premium amenities",
                     "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80")
        self.add_room("Economy Single", "Single", 1, 100.00, "Budget-friendly single room",
                     "https://images.unsplash.com/photo-1566665797739-1674de7a421a?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80")
        self.add_room("Standard Double", "Double", 2, 175.00, "Standard double room with twin beds",
                     "https://images.unsplash.com/photo-1631049307264-da0ec9d70304?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80")
    
    def create_user(self, name, email, password, phone, user_type="customer"):
        """Create a new user"""
        user_id = self.next_user_id
        self.next_user_id += 1
        
        user = {
            'id': user_id,
            'name': name,
            'email': email,
            'password_hash': generate_password_hash(password),
            'phone': phone,
            'type': user_type,
            'created_at': datetime.now()
        }
        
        key = f"{user_type}_{user_id}"
        self.users[key] = user
        return user_id
    
    def get_user(self, user_id, user_type="customer"):
        """Get user by ID"""
        key = f"{user_type}_{user_id}"
        return self.users.get(key)
    
    def get_user_by_email(self, email, user_type="customer"):
        """Get user by email"""
        for key, user in self.users.items():
            if user['email'] == email and user['type'] == user_type:
                return user
        return None
    
    def authenticate_user(self, email, password, user_type="customer"):
        """Authenticate user login"""
        user = self.get_user_by_email(email, user_type)
        if user and check_password_hash(user['password_hash'], password):
            return user
        return None
    
    def add_room(self, name, room_type, capacity, price, description, image=None):
        """Add a new room"""
        room_id = self.next_room_id
        self.next_room_id += 1
        
        if not image:
            image_map = {
                'Single': 'https://images.unsplash.com/photo-1586023492125-27b2c045efd7?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'Double': 'https://images.unsplash.com/photo-1618773928121-c32242e63f39?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80', 
                'Suite': 'https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80'
            }
            image = image_map.get(room_type, 'https://images.unsplash.com/photo-1566665797739-1674de7a421a?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80')
        
        room = {
            'id': room_id,
            'name': name,
            'type': room_type,
            'capacity': capacity,
            'price': price,
            'description': description,
            'image': image,
            'status': 'available',
            'cleaning_status': 'clean',
            'created_at': datetime.now()
        }
        
        self.rooms[room_id] = room
        return room_id
    
    def get_room(self, room_id):
        """Get room by ID"""
        return self.rooms.get(room_id)
    
    def get_all_rooms(self):
        """Get all rooms"""
        return list(self.rooms.values())
    
    def update_room_status(self, room_id, status):
        """Update room availability status"""
        if room_id in self.rooms:
            self.rooms[room_id]['status'] = status
            return True
        return False
    
    def update_room_cleaning_status(self, room_id, cleaning_status):
        """Update room cleaning status"""
        if room_id in self.rooms:
            self.rooms[room_id]['cleaning_status'] = cleaning_status
            return True
        return False
    
    def get_available_rooms(self, checkin_date, checkout_date):
        """Get rooms available for given dates"""
        available_rooms = []
        
        for room in self.rooms.values():
            if room['status'] != 'available':
                continue
                
            is_available = True
            for booking in self.bookings.values():
                if (booking['room_id'] == room['id'] and 
                    booking['status'] in ['confirmed', 'checked_in']):
                    
                    booking_checkin = datetime.strptime(booking['checkin_date'], '%Y-%m-%d')
                    booking_checkout = datetime.strptime(booking['checkout_date'], '%Y-%m-%d')
                    requested_checkin = datetime.strptime(checkin_date, '%Y-%m-%d')
                    requested_checkout = datetime.strptime(checkout_date, '%Y-%m-%d')
                    
                    if (requested_checkin < booking_checkout and 
                        requested_checkout > booking_checkin):
                        is_available = False
                        break
            
            if is_available:
                available_rooms.append(room)
        
        return available_rooms
    
    def create_booking(self, user_id, room_id, checkin_date, checkout_date, total_price):
        """Create a new booking"""
        booking_id = f"HTL{self.next_booking_id:06d}"
        self.next_booking_id += 1
        
        booking = {
            'id': booking_id,
            'user_id': user_id,
            'room_id': room_id,
            'checkin_date': checkin_date,
            'checkout_date': checkout_date,
            'total_price': total_price,
            'status': 'confirmed',
            'created_at': datetime.now(),
            'payment_status': 'paid'
        }
        
        self.bookings[booking_id] = booking
        return booking_id
    
    def get_booking(self, booking_id):
        """Get booking by ID"""
        return self.bookings.get(booking_id)
    
    def get_user_bookings(self, user_id):
        """Get all bookings for a user"""
        user_bookings = []
        for booking in self.bookings.values():
            if booking['user_id'] == user_id:
                room = self.get_room(booking['room_id'])
                booking_with_room = booking.copy()
                booking_with_room['room'] = room
                user_bookings.append(booking_with_room)
        
        user_bookings.sort(key=lambda x: x['created_at'], reverse=True)
        return user_bookings
    
    def get_bookings_by_date(self, date):
        """Get all bookings for a specific date"""
        date_bookings = []
        for booking in self.bookings.values():
            booking_checkin = datetime.strptime(booking['checkin_date'], '%Y-%m-%d')
            booking_checkout = datetime.strptime(booking['checkout_date'], '%Y-%m-%d')
            check_date = datetime.strptime(date, '%Y-%m-%d')
            
            if booking_checkin <= check_date < booking_checkout:
                user = self.get_user(booking['user_id'])
                room = self.get_room(booking['room_id'])
                booking_with_details = booking.copy()
                booking_with_details['user'] = user
                booking_with_details['room'] = room
                date_bookings.append(booking_with_details)
        
        return date_bookings
    
    def create_discount(self, name, percentage, start_date, end_date):
        """Create a new discount"""
        discount_id = self.next_discount_id
        self.next_discount_id += 1
        
        discount = {
            'id': discount_id,
            'name': name,
            'percentage': percentage,
            'start_date': start_date,
            'end_date': end_date,
            'active': True,
            'created_at': datetime.now()
        }
        
        self.discounts[discount_id] = discount
        return discount_id
    
    def get_active_discount(self):
        """Get currently active discount"""
        today = datetime.now().strftime('%Y-%m-%d')
        
        for discount in self.discounts.values():
            if (discount['active'] and 
                discount['start_date'] <= today <= discount['end_date']):
                return discount
        
        return None
    
    def get_all_discounts(self):
        """Get all discounts"""
        return list(self.discounts.values())
    
    def get_admin_stats(self):
        """Get admin dashboard statistics"""
        total_rooms = len(self.rooms)
        total_bookings = len(self.bookings)
        
        confirmed_bookings = sum(1 for b in self.bookings.values() if b['status'] == 'confirmed')
        
        total_revenue = sum(b['total_price'] for b in self.bookings.values())
        
        today = datetime.now().strftime('%Y-%m-%d')
        today_bookings = len(self.get_bookings_by_date(today))
        
        return {
            'total_rooms': total_rooms,
            'total_bookings': total_bookings,
            'confirmed_bookings': confirmed_bookings,
            'total_revenue': total_revenue,
            'today_bookings': today_bookings
        }
    
    def generate_income_report(self, month):
        """Generate income report for a specific month"""
        start_date = datetime.strptime(f"{month}-01", '%Y-%m-%d')
        if start_date.month == 12:
            end_date = datetime(start_date.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(start_date.year, start_date.month + 1, 1) - timedelta(days=1)
        
        monthly_bookings = []
        total_income = 0
        
        for booking in self.bookings.values():
            booking_date = booking['created_at']
            if start_date <= booking_date <= end_date:
                room = self.get_room(booking['room_id'])
                user = self.get_user(booking['user_id'])
                booking_with_details = booking.copy()
                booking_with_details['room'] = room
                booking_with_details['user'] = user
                monthly_bookings.append(booking_with_details)
                total_income += booking['total_price']
        
        return {
            'month': month,
            'bookings': monthly_bookings,
            'total_income': total_income,
            'booking_count': len(monthly_bookings)
        }
