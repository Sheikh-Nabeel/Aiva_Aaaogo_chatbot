
from pymongo import MongoClient
from typing import Optional, Dict, List
from datetime import datetime
from .schema import infer_intent
import hashlib

_client = None
_db = None

def init_db(uri: str, db_name: str):
    global _client, _db
    try:
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        _db = _client[db_name]
        # Test connection
        _client.admin.command('ping')
        print(f"Successfully connected to MongoDB database: {db_name}")
        return _db
    except Exception as e:
        print(f"Failed to connect to MongoDB: {e}")
        return None

def get_db():
    return _db

# ---- User Management Functions ----
def create_user(user_data: Dict) -> Optional[str]:
    """Create a new user in the database"""
    db = get_db()
    if db is None:
        return None
    
    try:
        # Add timestamp
        user_data['createdAt'] = datetime.utcnow()
        user_data['updatedAt'] = datetime.utcnow()
        
        # Insert user
        result = db.users.insert_one(user_data)
        return str(result.inserted_id)
    except Exception as e:
        print(f"Error creating user: {e}")
        return None

def get_user_by_id(user_id: str) -> Optional[Dict]:
    """Get user by MongoDB ObjectId or custom user_id"""
    db = get_db()
    if db is None:
        return None
    
    try:
        # Try to find by custom user_id first, then by MongoDB _id
        user = db.users.find_one({"$or": [{"user_id": user_id}, {"_id": user_id}]}, {"password": 0})
        if user and "_id" in user:
            user["_id"] = str(user["_id"])
        return user
    except Exception as e:
        print(f"Error getting user: {e}")
        return None

def get_user_by_phone(phone: str) -> Optional[Dict]:
    """Get user by phone number"""
    db = get_db()
    if db is None:
        return None
    
    try:
        user = db.users.find_one({"phoneNumber": phone}, {"password": 0})
        if user and "_id" in user:
            user["_id"] = str(user["_id"])
        return user
    except Exception as e:
        print(f"Error getting user by phone: {e}")
        return None

def get_user_by_email(email: str) -> Optional[Dict]:
    """Get user by email address"""
    db = get_db()
    if db is None:
        return None
    
    try:
        user = db.users.find_one({"email": email.lower()}, {"password": 0})
        if user and "_id" in user:
            user["_id"] = str(user["_id"])
        return user
    except Exception as e:
        print(f"Error getting user by email: {e}")
        return None

def get_user_by_username(username: str) -> Optional[Dict]:
    """Get user by username"""
    db = get_db()
    if db is None:
        return None
    
    try:
        user = db.users.find_one({"username": username}, {"password": 0})
        if user and "_id" in user:
            user["_id"] = str(user["_id"])
        return user
    except Exception as e:
        print(f"Error getting user by username: {e}")
        return None

def update_user(user_id: str, update_data: Dict) -> bool:
    """Update user information"""
    db = get_db()
    if db is None:
        return False
    
    try:
        update_data['updatedAt'] = datetime.utcnow()
        result = db.users.update_one(
            {"$or": [{"user_id": user_id}, {"_id": user_id}]},
            {"$set": update_data}
        )
        return result.modified_count > 0
    except Exception as e:
        print(f"Error updating user: {e}")
        return False

def get_user_referrals(user_id: str, level: int = 1) -> List[Dict]:
    """Get user referrals by level (1-4)"""
    db = get_db()
    if db is None:
        return []
    
    try:
        field_map = {
            1: "directReferrals",
            2: "level2Referrals", 
            3: "level3Referrals",
            4: "level4Referrals"
        }
        
        if level not in field_map:
            return []
            
        user = db.users.find_one({"$or": [{"user_id": user_id}, {"_id": user_id}]})
        if not user:
            return []
            
        referral_ids = user.get(field_map[level], [])
        referrals = list(db.users.find(
            {"_id": {"$in": referral_ids}},
            {"password": 0, "otp": 0, "resetOtp": 0}
        ))
        
        for referral in referrals:
            if "_id" in referral:
                referral["_id"] = str(referral["_id"])
                
        return referrals
    except Exception as e:
        print(f"Error getting user referrals: {e}")
        return []

def get_drivers_by_location(lat: float, lng: float, radius_km: float = 10) -> List[Dict]:
    """Get active drivers within specified radius"""
    db = get_db()
    if db is None:
        return []
    
    try:
        drivers = list(db.users.find({
            "role": "driver",
            "isActive": True,
            "driverStatus": "available",
            "currentLocation": {
                "$near": {
                    "$geometry": {"type": "Point", "coordinates": [lng, lat]},
                    "$maxDistance": radius_km * 1000  # Convert km to meters
                }
            }
        }, {"password": 0, "otp": 0, "resetOtp": 0}))
        
        for driver in drivers:
            if "_id" in driver:
                driver["_id"] = str(driver["_id"])
                
        return drivers
    except Exception as e:
        print(f"Error getting drivers by location: {e}")
        return []

def get_user_wallet_balance(user_id: str) -> Optional[Dict]:
    """Get user wallet balance"""
    db = get_db()
    if db is None:
        return None
    
    try:
        user = db.users.find_one(
            {"$or": [{"user_id": user_id}, {"_id": user_id}]},
            {"wallet": 1, "mlmBalance": 1}
        )
        if user:
            return {
                "wallet": user.get("wallet", {}),
                "mlmBalance": user.get("mlmBalance", {})
            }
        return None
    except Exception as e:
        print(f"Error getting wallet balance: {e}")
        return None

# ---- Chat History Management ----
def save_chat_message(user_id: str, message: str, response: str, conversation_id: Optional[str] = None) -> bool:
    """Save chat message and response to database"""
    db = get_db()
    if db is None:
        return False
    
    try:
        chat_data = {
            "user_id": user_id,
            "conversation_id": conversation_id or user_id,
            "message": message,
            "response": response,
            "timestamp": datetime.utcnow()
        }
        db.chat_history.insert_one(chat_data)
        return True
    except Exception as e:
        print(f"Error saving chat message: {e}")
        return False

def get_chat_history(user_id: str, limit: int = 10) -> List[Dict]:
    """Get recent chat history for a user"""
    db = get_db()
    if db is None:
        return []
    
    try:
        history = list(db.chat_history.find(
            {"user_id": user_id},
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit))
        return history
    except Exception as e:
        print(f"Error getting chat history: {e}")
        return []

# ---- Enhanced realtime queries based on intents ----
def handle_realtime(query: str, role: str, user_id: Optional[str] = None) -> Optional[str]:
    """Route to MongoDB collections based on simple intent detection."""
    db = get_db()
    if db is None:
        return None

    intent = infer_intent(query)

    try:
        if intent == 'wallet_balance' and user_id:
            # First try user's wallet field
            user = db.users.find_one(
                {"$or": [{"user_id": user_id}, {"_id": user_id}]},
                {"wallet": 1, "mlmBalance": 1}
            )
            if user:
                wallet = user.get('wallet', {})
                mlm_balance = user.get('mlmBalance', {})
                
                if wallet.get('balance') is not None:
                    return f"Your current wallet balance is {wallet.get('balance', 0)} AED."
                elif mlm_balance.get('total') is not None:
                    return f"Your current MLM balance is {mlm_balance.get('total', 0)} AED."
            
            # Fallback to separate wallets collection
            rec = db.wallets.find_one({"user_id": user_id}, {"_id": 0, "balance": 1, "currency": 1})
            if rec:
                return f"Your current wallet balance is {rec.get('balance', 0)} {rec.get('currency', 'AED')}."

        if intent == 'monthly_earnings' and user_id:
            # Check user's MLM balance transactions
            user = db.users.find_one(
                {"$or": [{"user_id": user_id}, {"_id": user_id}]},
                {"mlmBalance.transactions": 1}
            )
            
            if user and user.get('mlmBalance', {}).get('transactions'):
                transactions = user['mlmBalance']['transactions']
                current_month_total = sum(t.get('amount', 0) for t in transactions 
                                        if t.get('createdAt', {}).month == datetime.utcnow().month)
                if current_month_total > 0:
                    return f"Your total earnings this month are {current_month_total} AED."
            
            # Fallback to separate earnings collection
            rec = db.earnings.aggregate([
                {"$match": {"user_id": user_id}},
                {"$group": {"_id": None, "month_total": {"$sum": "$amount"}}}
            ])
            rec = list(rec)
            if rec:
                return f"Your total earnings this month are {rec[0]['month_total']} AED."

        if intent == 'booking_status' and user_id:
            booking = db.bookings.find_one({"user_id": user_id}, sort=[("createdAt", -1)], projection={"_id": 0, "status": 1})
            if booking:
                return f"Your latest booking status is: {booking.get('status','pending')}."
        
        # New intents for user profile information
        if intent == 'profile_info' and user_id:
            user = db.users.find_one(
                {"$or": [{"user_id": user_id}, {"_id": user_id}]},
                {"firstName": 1, "lastName": 1, "email": 1, "phoneNumber": 1, "role": 1, "kycStatus": 1}
            )
            if user:
                name = f"{user.get('firstName', '')} {user.get('lastName', '')}".strip()
                return f"Hello {name}! Your profile shows you're registered as a {user.get('role', 'user')} with KYC status: {user.get('kycStatus', 'pending')}."
        
        if intent == 'referral_info' and user_id:
            user = db.users.find_one(
                {"$or": [{"user_id": user_id}, {"_id": user_id}]},
                {"sponsorId": 1, "directReferrals": 1, "level": 1}
            )
            if user:
                referral_count = len(user.get('directReferrals', []))
                return f"Your sponsor ID is {user.get('sponsorId', 'N/A')}. You have {referral_count} direct referrals and are at level {user.get('level', 0)}."

        # Add more intents/collections here
    except Exception as e:
        # Silently ignore DB errors in DEV; production should log
        print(f"Error in handle_realtime: {e}")
        return None

    return None
