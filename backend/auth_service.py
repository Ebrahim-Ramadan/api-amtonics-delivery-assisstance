
import hashlib
import secrets
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.database import User, Driver

class AuthService:
    def generate_token(self, length=32):
        return secrets.token_urlsafe(length)

    def set_email_verification(self, db: Session, user: User):
        token = self.generate_token()
        user.email_verification_token = token
        user.is_email_verified = False
        db.commit()
        return token

    def verify_email(self, db: Session, token: str):
        user = db.query(User).filter(User.email_verification_token == token).first()
        if user:
            user.is_email_verified = True
            user.email_verification_token = None
            db.commit()
            return True
        return False

    def set_password_reset(self, db: Session, user: User):
        token = self.generate_token()
        expiry = datetime.utcnow() + timedelta(hours=1)
        user.password_reset_token = token
        user.password_reset_expiry = expiry
        db.commit()
        return token, expiry

    def verify_password_reset_token(self, db: Session, token: str):
        user = db.query(User).filter(User.password_reset_token == token).first()
        if user and user.password_reset_expiry and user.password_reset_expiry > datetime.utcnow():
            return user
        return None

    def reset_password(self, db: Session, token: str, new_password: str):
        user = self.verify_password_reset_token(db, token)
        if not user:
            return False, "Invalid or expired token"
        user.password_hash = self.hash_password(new_password)
        user.password_reset_token = None
        user.password_reset_expiry = None
        db.commit()
        return True, "Password reset successfully"

    def send_email(self, to_email: str, subject: str, body: str):
        # Placeholder for email sending logic (e.g., FastAPI-Mail, SMTP, etc.)
        print(f"[EMAIL] To: {to_email}\nSubject: {subject}\nBody: {body}")
    def __init__(self):
        self.salt = "delivery-system-salt"  # In production, use per-user salts
    
    def hash_password(self, password: str) -> str:
        """Hash password using SHA256 with salt"""
        return hashlib.sha256((password + self.salt).encode()).hexdigest()
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return self.hash_password(plain_password) == hashed_password
    
    def create_user(self, db: Session, username: str, password: str, role: str, 
                   full_name: str, email: str = None, phone: str = None):
        """Create a new user"""
        # Check if user already exists
        existing_user = db.query(User).filter(User.username == username).first()
        if existing_user:
            return None, "Username already exists"
        
        # Create user
        user = User(
            username=username,
            password_hash=self.hash_password(password),
            role=role,
            full_name=full_name,
            email=email,
            phone=phone
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        
        # If user is a driver, create driver profile
        if role == "driver":
            driver_id = f"DRV{user.id:03d}"
            driver = Driver(
                user_id=user.id,
                driver_id=driver_id,
                vehicle_type="bike",  # default
                current_status="available"
            )
            db.add(driver)
            db.commit()
        
        return user, "User created successfully"
    
    def authenticate_user(self, db: Session, username: str, password: str):
        """Authenticate user"""
        user = db.query(User).filter(User.username == username).first()
        if not user:
            return None, "User not found"
        
        if not user.is_active:
            return None, "User account is disabled"
        
        if not self.verify_password(password, user.password_hash):
            return None, "Invalid password"
        
        user.last_login = datetime.utcnow()
        db.commit()
        
        return user, "Login successful"
    
    def get_driver_profile(self, db: Session, user_id: int):
        """Get driver profile for user"""
        return db.query(Driver).filter(Driver.user_id == user_id).first()
    
    def change_password(self, db: Session, user_id: int, old_password: str, new_password: str):
        """Change user password"""
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return False, "User not found"
        
        if not self.verify_password(old_password, user.password_hash):
            return False, "Current password is incorrect"
        
        user.password_hash = self.hash_password(new_password)
        db.commit()
        return True, "Password changed successfully"


auth_service = AuthService()