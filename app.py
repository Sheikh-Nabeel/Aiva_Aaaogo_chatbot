
from flask import Flask, request, jsonify
from utils.nlp import normalize, safe_autocorrect, fuzzy_best_match, smart_question_match, enhanced_fuzzy_match
from utils.db import (init_db, get_db, handle_realtime, save_chat_message, get_user_by_id, 
                      create_user, get_chat_history, get_user_by_phone, get_user_by_email, 
                      get_user_by_username, get_user_referrals, get_drivers_by_location, 
                      get_user_wallet_balance, update_user)
from utils.personality import classify_and_style_response
from config import settings
import json
import time
import uuid

app = Flask(__name__)

with open("data/aiva_faqs_professional.json", "r", encoding="utf-8") as f:
    FAQ_DATA = json.load(f)

# Flatten all FAQs from all sections into a single list
FAQS = []
for section_name, section_data in FAQ_DATA.items():
    # Handle both old format (direct list) and new format (with description)
    if isinstance(section_data, list):
        # Old format: section_data is directly a list of questions
        FAQS.extend(section_data)
    elif isinstance(section_data, dict) and "questions" in section_data:
        # New format: section_data has description and questions
        FAQS.extend(section_data["questions"])
    else:
        # Fallback: try to extend if it's iterable
        try:
            FAQS.extend(section_data)
        except (TypeError, AttributeError):
            continue

QUESTIONS = [q["question"].lower() for q in FAQS]
FAQ_MAP = { q["question"].lower(): q for q in FAQS }

# In-memory context store: {conversation_id: [ {role: 'user/assistant', 'text': str, 'ts': float}, ... ]}
CONTEXT = {}

def remember(conv_id: str, role: str, text: str):
    if not conv_id:
        return
    CONTEXT.setdefault(conv_id, [])
    CONTEXT[conv_id].append({"role": role, "text": text, "ts": time.time()})
    # trim
    if len(CONTEXT[conv_id]) > settings.CONTEXT_WINDOW:
        CONTEXT[conv_id] = CONTEXT[conv_id][-settings.CONTEXT_WINDOW:]

# Initialize database on startup
try:
    init_db(settings.MONGO_URI, settings.MONGO_DB)
except Exception:
    pass

@app.route("/personalized-greeting", methods=["GET"])
def personalized_greeting():
    """Get a personalized greeting for a user"""
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "User ID is required"}), 400
    
    user = get_user_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    # Get user's name (first name or username)
    name = user.get("firstName", user.get("username", "there"))
    
    greeting = f"Hi {name}! How can I help you today?"
    return jsonify({"greeting": greeting, "user": {"name": name, "user_id": user_id}})

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True) or {}
    message = data.get("message", "")
    role = (data.get("role") or data.get("user_role") or "public").lower()
    conversation_id = data.get("conversation_id")  # optional
    user_id = data.get("user_id")  # for realtime db queries
    phone = data.get("phone")  # for user identification
    user_name = data.get("user_name")  # optional user name
    
    # Validate user role
    valid_roles = ["customer", "driver", "admin", "superadmin", "service_provider", "public"]
    if role not in valid_roles:
        role = "public"

    if not message.strip():
        return jsonify({"reply": "Please type something."}), 400

    # Generate user_id if not provided
    if not user_id and phone:
        user_id = f"user_{phone}"
    elif not user_id:
        user_id = f"guest_{str(uuid.uuid4())[:8]}"

    # Generate conversation_id if not provided
    if not conversation_id:
        conversation_id = f"conv_{user_id}_{str(uuid.uuid4())[:8]}"

    # Check if user exists in database, create if not (only for users with phone numbers)
    if phone:
        existing_user = get_user_by_id(user_id)
        if not existing_user:
            user_data = {
                "user_id": user_id,
                "phone": phone,
                "name": user_name or "Unknown",
                "role": role,
                "status": "active"
            }
            # Add services array for service providers
            if role == "service_provider":
                user_data["services"] = []
            create_user(user_data)

    # Get personalized greeting if user exists
    user = get_user_by_id(user_id)
    personalized = False
    name = None
    if user:
        # Get user's name (first name, username, or name field)
        name = user.get("firstName", user.get("username", user.get("name", user_name)))
        personalized = True
    elif user_name:
        # Use provided user_name even if user not in database
        name = user_name
        personalized = True

    # Normalize and autocorrect
    norm = normalize(message)
    if settings.AUTOCORRECT_ENABLED:
        corrected = safe_autocorrect(norm)
    else:
        corrected = norm

    # Enhanced fuzzy match questions with smart matching
    # Try smart question matching first
    smart_matches, match_strategy = smart_question_match(corrected.lower(), QUESTIONS)
    
    reply = None
    source = "faq"
    matched_question = None
    score = 0
    
    # Handle greetings specially
    if match_strategy == "greeting":
        # Provide appropriate greeting response
        if name:
            reply = f"Hello {name}! Welcome to AAAO Go. How may I assist you today?"
        else:
            reply = "Hello! Welcome to AAAO Go. How may I assist you today?"
        source = "greeting"
    elif smart_matches:
        # Choose best allowed by role from smart matches
        for cand, match_score, idx in smart_matches:
            item = FAQ_MAP.get(cand)
            if not item:
                continue
            allowed = item.get("roles_allowed", ["public"])
            if role in [r.lower() for r in allowed]:
                reply = item["answer"]
                matched_question = item["question"]
                score = match_score
                source = f"faq_{match_strategy}"
                break
    
    # Fallback to regular fuzzy matching if smart matching didn't work
    if not reply:
        # Use higher score cutoff (80) to prevent weak matches like 'Hello' to unrelated questions
        candidates = fuzzy_best_match(corrected.lower(), QUESTIONS, limit=settings.MAX_SUGGESTIONS, score_cutoff=80)
        
        # Choose best allowed by role
        for cand, match_score, idx in candidates:
            item = FAQ_MAP.get(cand)
            if not item:
                continue
            allowed = item.get("roles_allowed", ["public"])
            if role in [r.lower() for r in allowed]:
                reply = item["answer"]
                matched_question = item["question"]
                score = match_score
                source = "faq_fallback"
                break
        
        # Generate helpful suggestions if no exact match found
        if not reply:
            suggestion_matches = fuzzy_best_match(corrected.lower(), QUESTIONS, limit=3, score_cutoff=30)
            
            if suggestion_matches:
                suggestions = []
                for cand, match_score, idx in suggestion_matches:
                    item = FAQ_MAP.get(cand)
                    if item and role in [r.lower() for r in item.get("roles_allowed", ["public"])]:
                        suggestions.append(item["question"])
                
                if suggestions:
                    reply = f"I couldn't find an exact match, but here are some related questions you might be interested in:\n\n" + "\n".join([f"• {q}" for q in suggestions[:3]])
                    source = "suggestions"

    # Realtime DB fallback
    if not reply:
        rt = handle_realtime(corrected, role, user_id=user_id)
        if rt:
            reply = rt
            source = "mongodb"

    # Final fallback with helpful suggestions
    if not reply:
        # Try to provide a more helpful fallback based on common question patterns
        message_lower = corrected.lower()
        
        if any(word in message_lower for word in ['price', 'cost', 'fee', 'charge', 'payment']):
            reply = "I'd be happy to help with pricing information. You can ask me about service fees, commission rates, or membership costs. What specific pricing would you like to know about?"
        elif any(word in message_lower for word in ['how', 'work', 'process', 'step']):
            reply = "I can explain how our services work. You can ask me about the booking process, how to become a driver, or how our platform operates. What would you like to know more about?"
        elif any(word in message_lower for word in ['safe', 'security', 'protect', 'privacy']):
            reply = "Safety and security are important to us. I can answer questions about data protection, payment security, or safety measures. What specific safety concern can I help with?"
        elif any(word in message_lower for word in ['sign', 'register', 'join', 'account']):
            reply = "I can help with account and registration questions. You can ask about signing up, account requirements, or the registration process. What would you like to know?"
        else:
            reply = "I'm here to assist you with AAAO Go services. How may I help you today?"
        
        source = "fallback"

    # Replace placeholders in FAQ answers
    if reply and name:
        reply = reply.replace("{username}", name)
        
        # Get time of day greeting
        from datetime import datetime
        current_hour = datetime.now().hour
        if 5 <= current_hour < 12:
            time_of_day = "morning"
        elif 12 <= current_hour < 17:
            time_of_day = "afternoon"
        elif 17 <= current_hour < 22:
            time_of_day = "evening"
        else:
            time_of_day = "evening"
        
        reply = reply.replace("{time_of_day}", time_of_day)
    
    # Apply AIVA Smart Personality Handling System
    styled_reply, personality_zone, zone_info = classify_and_style_response(
        message, reply, name if personalized else None
    )

    # Save chat to database
    save_chat_message(user_id, message, styled_reply, conversation_id)

    # Remember in memory context
    remember(conversation_id, "user", message)
    remember(conversation_id, "assistant", styled_reply)

    response_data = {
        "reply": styled_reply,
        "meta": {
            "user_id": user_id,
            "conversation_id": conversation_id,
            "source": source,
            "corrected": corrected,
            "role": role,
            "user_name": name if personalized else None,
            "personality_zone": personality_zone,
            "zone_info": zone_info
        }
    }

    if matched_question:
        response_data["meta"]["matched_question"] = matched_question
        response_data["meta"]["score"] = score

    return jsonify(response_data)

@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok"}

@app.route("/user/<user_id>", methods=["GET"])
def get_user(user_id):
    """Get user information by user_id"""
    user = get_user_by_id(user_id)
    if user:
        return jsonify({"user": user})
    return jsonify({"error": "User not found"}), 404

@app.route("/user", methods=["POST"])
def create_new_user():
    """Create a new user"""
    data = request.get_json(force=True) or {}
    
    required_fields = ["phone"]
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400
    
    # Validate role
    valid_roles = ["customer", "driver", "admin", "superadmin", "service_provider", "public"]
    role = data.get("role", "public").lower()
    if role not in valid_roles:
        return jsonify({"error": f"Invalid role. Must be one of: {valid_roles}"}), 400
    
    # Generate user_id from phone
    user_id = f"user_{data['phone']}"
    data["user_id"] = user_id
    data["role"] = role
    
    # Set defaults
    data.setdefault("name", "Unknown")
    data.setdefault("status", "active")
    
    # Add services array for service providers
    if role == "service_provider":
        data["services"] = data.get("services", [])
    
    result = create_user(data)
    if result:
        return jsonify({"message": "User created successfully", "user_id": user_id, "role": role})
    return jsonify({"error": "Failed to create user"}), 500

@app.route("/chat/history/<user_id>", methods=["GET"])
def get_user_chat_history(user_id):
    """Get chat history for a user"""
    limit = request.args.get("limit", 10, type=int)
    history = get_chat_history(user_id, limit)
    return jsonify({"chat_history": history})

@app.route("/users", methods=["GET"])
def list_users():
    """List all users (for admin purposes)"""
    db = get_db()
    if db is None:
        return jsonify({"error": "Database not available"}), 500
    
    try:
        users = list(db.users.find({}, {"password": 0, "otp": 0, "resetOtp": 0}).limit(100))
        for user in users:
            if "_id" in user:
                user["_id"] = str(user["_id"])
        return jsonify({"users": users, "count": len(users)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/user/phone/<phone>", methods=["GET"])
def get_user_by_phone_endpoint(phone):
    """Get user by phone number"""
    user = get_user_by_phone(phone)
    if user:
        return jsonify({"user": user})
    return jsonify({"error": "User not found"}), 404

@app.route("/user/email/<email>", methods=["GET"])
def get_user_by_email_endpoint(email):
    """Get user by email address"""
    user = get_user_by_email(email)
    if user:
        return jsonify({"user": user})
    return jsonify({"error": "User not found"}), 404

@app.route("/user/username/<username>", methods=["GET"])
def get_user_by_username_endpoint(username):
    """Get user by username"""
    user = get_user_by_username(username)
    if user:
        return jsonify({"user": user})
    return jsonify({"error": "User not found"}), 404

@app.route("/user/<user_id>/referrals", methods=["GET"])
def get_user_referrals_endpoint(user_id):
    """Get user referrals by level"""
    level = request.args.get("level", 1, type=int)
    if level not in [1, 2, 3, 4]:
        return jsonify({"error": "Level must be between 1 and 4"}), 400
    
    referrals = get_user_referrals(user_id, level)
    return jsonify({"referrals": referrals, "level": level, "count": len(referrals)})

@app.route("/user/<user_id>/wallet", methods=["GET"])
def get_user_wallet_endpoint(user_id):
    """Get user wallet balance"""
    wallet_data = get_user_wallet_balance(user_id)
    if wallet_data:
        return jsonify({"wallet_data": wallet_data})
    return jsonify({"error": "User not found or no wallet data"}), 404

@app.route("/drivers/nearby", methods=["POST"])
def get_nearby_drivers():
    """Get drivers near a location"""
    data = request.get_json(force=True) or {}
    
    required_fields = ["lat", "lng"]
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400
    
    lat = data["lat"]
    lng = data["lng"]
    radius_km = data.get("radius_km", 10)
    
    try:
        drivers = get_drivers_by_location(lat, lng, radius_km)
        return jsonify({"drivers": drivers, "count": len(drivers), "radius_km": radius_km})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/user/<user_id>/update", methods=["PUT"])
def update_user_endpoint(user_id):
    """Update user information"""
    data = request.get_json(force=True) or {}
    
    # Remove sensitive fields that shouldn't be updated via API
    sensitive_fields = ["password", "otp", "resetOtp", "_id", "createdAt"]
    for field in sensitive_fields:
        data.pop(field, None)
    
    if not data:
        return jsonify({"error": "No valid fields to update"}), 400
    
    success = update_user(user_id, data)
    if success:
        return jsonify({"message": "User updated successfully"})
    return jsonify({"error": "Failed to update user or user not found"}), 404

@app.route("/personality/test", methods=["POST"])
def test_personality():
    """Test the personality handling system"""
    data = request.get_json(force=True) or {}
    message = data.get("message", "")
    user_name = data.get("user_name")
    
    if not message.strip():
        return jsonify({"error": "Message is required"}), 400
    
    # Test the personality classification
    from utils.personality import personality_handler
    
    zone = personality_handler.classify_message(message)
    is_greeting = personality_handler.is_greeting(message)
    zone_info = personality_handler.get_zone_info(zone)
    
    # Apply styling to a sample response
    sample_reply = "Thank you for your question! I'm here to help you with AAAO Go."
    styled_reply = personality_handler.apply_personality_style(
        sample_reply, zone, user_name, is_greeting
    )
    
    return jsonify({
        "message": message,
        "personality_zone": zone,
        "zone_info": zone_info,
        "is_greeting": is_greeting,
        "sample_reply": sample_reply,
        "styled_reply": styled_reply
    })

@app.route("/personality/zones", methods=["GET"])
def get_personality_zones():
    """Get information about all personality zones"""
    from utils.personality import personality_handler
    
    zones = {}
    for zone_num in [1, 2, 3, 4]:
        zones[f"zone_{zone_num}"] = personality_handler.get_zone_info(zone_num)
    
    return jsonify({
        "zones": zones,
        "description": "AIVA Smart Personality Handling System - 4 Personality Zones",
        "guide_location": "data/aiva_personality_guide.md"
    })

if __name__ == "__main__":
    app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
