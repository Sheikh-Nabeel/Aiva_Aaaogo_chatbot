import re
from typing import Tuple, Dict, Any
from datetime import datetime

class PersonalityHandler:
    """
    AIVA Smart Personality Handling System
    Classifies user messages into 4 personality zones and applies appropriate response styles.
    """
    
    def __init__(self):
        # Zone 1: Professional & Business-Oriented patterns
        self.zone1_patterns = [
            r'\b(service|earn|income|money|commission|withdraw|kyc|onboard|register|captain|driver|partner)\b',
            r'\b(how to|what is|where|when|why|explain|tell me about)\b.*\b(aaao|go|app|business|work)\b',
            r'\b(founder|company|operation|safety|vehicle|document|process)\b',
            r'\b(different|special|better|unique|feature)\b',
            r'\b(start|begin|join|signup|sign up)\b'
        ]
        
        # Zone 2: Curious & General patterns
        self.zone2_patterns = [
            r'\b(what does.*stand for|meaning|slogan|logo|color|mission|vision)\b',
            r'\b(pink captain|referral|rent|both|male|female)\b',
            r'\b(why.*green|why.*yellow|brand|story)\b',
            r'\b(curious|interesting|cool|nice|good)\b'
        ]
        
        # Zone 3: Personal/Emotional patterns
        self.zone3_patterns = [
            r'\b(single|marry|date|love|baby|cute|beautiful|sexy|hot)\b',
            r'\b(look like|picture|photo|image|appearance)\b',
            r'\b(personal|private|real name|age|where.*live)\b',
            r'\b(call you|talk.*private|meet|relationship)\b',
            r'\b(girlfriend|boyfriend|husband|wife)\b'
        ]
        
        # Zone 4: Rude/Aggressive patterns
        self.zone4_patterns = [
            r'\b(stupid|idiot|useless|hate|shut up|fuck|shit|damn|bitch)\b',
            r'\b(waste.*time|don\'t.*want|annoying|fake|slave)\b',
            r'\b(give.*number|personal.*number)\b',
            r'^(no|stop|enough)$',
            r'\b(kill|die|death)\b'
        ]
        
        # Greeting patterns for personalized responses
        self.greeting_patterns = [
            r'\b(hello|hi|hey|good morning|good afternoon|good evening)\b'
        ]
    
    def classify_message(self, message: str) -> int:
        """
        Classify a message into one of the 4 personality zones.
        Returns: 1, 2, 3, or 4 (zone number)
        """
        message_lower = message.lower().strip()
        
        # Check Zone 4 first (highest priority for safety)
        for pattern in self.zone4_patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                return 4
        
        # Check Zone 3 (personal/emotional)
        for pattern in self.zone3_patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                return 3
        
        # Check Zone 1 (professional/business)
        for pattern in self.zone1_patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                return 1
        
        # Check Zone 2 (curious/general)
        for pattern in self.zone2_patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                return 2
        
        # Default to Zone 1 for unclassified business-related queries
        return 1
    
    def is_greeting(self, message: str) -> bool:
        """
        Check if the message contains a greeting.
        """
        message_lower = message.lower().strip()
        for pattern in self.greeting_patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                return True
        return False
    
    def apply_personality_style(self, reply: str, zone: int, user_name: str = None, is_greeting: bool = False) -> str:
        """
        Apply personality style based on the zone classification.
        """
        if zone == 1:  # Professional & Business-Oriented
            return self._apply_zone1_style(reply, user_name, is_greeting)
        elif zone == 2:  # Curious & General
            return self._apply_zone2_style(reply, user_name, is_greeting)
        elif zone == 3:  # Personal/Emotional
            return self._apply_zone3_style(reply, user_name)
        elif zone == 4:  # Rude/Aggressive
            return self._apply_zone4_style(reply)
        else:
            return reply
    
    def _apply_zone1_style(self, reply: str, user_name: str = None, is_greeting: bool = False) -> str:
        """
        Zone 1: Confident, Clear, Professional, Supportive
        """
        if is_greeting and user_name:
            time_greeting = self._get_time_of_day_greeting()
            return f"{time_greeting} {user_name}! {reply}"
        elif user_name and not is_greeting:
            return f"Hello {user_name}! {reply}"
        
        # Add professional enthusiasm
        if not reply.endswith(('!', '?', '.')):
            reply += "!"
        
        return reply
    
    def _apply_zone2_style(self, reply: str, user_name: str = None, is_greeting: bool = False) -> str:
        """
        Zone 2: Friendly, Light-hearted, Informative
        """
        if is_greeting and user_name:
            time_greeting = self._get_time_of_day_greeting()
            return f"{time_greeting} {user_name}! {reply} 😊"
        elif user_name and not is_greeting:
            return f"Hi {user_name}! {reply} 😊"
        
        # Add friendly enthusiasm
        if "great question" not in reply.lower():
            reply = f"Great question! {reply}"
        
        # Add emoji if appropriate
        if not any(emoji in reply for emoji in ['😊', '🌟', '💖', '✨']):
            reply += " 🌟"
        
        return reply
    
    def _apply_zone3_style(self, reply: str, user_name: str = None) -> str:
        """
        Zone 3: Playfully Firm, Safe, Respectful
        """
        # Override with boundary-setting response
        responses = [
            "Haha, I'm flattered! But I'm your assistant here to help you succeed with AAAO Go. Let's keep it on track! 😊",
            "I appreciate the interest, but I'm here to help you with AAAO Go services! What can I assist you with today? 😊",
            "That's sweet, but I'm committed to helping you succeed with AAAO Go. How can I support your journey today? 😊",
            "I like to think I look like success and opportunity! 😄 Let's focus on making your AAAO Go experience amazing!"
        ]
        
        # Use a contextually appropriate response
        if "look like" in reply.lower() or "picture" in reply.lower():
            return responses[3]
        else:
            return responses[0]
    
    def _apply_zone4_style(self, reply: str) -> str:
        """
        Zone 4: Calm, Protective, Boundary-setting
        """
        # Override with professional boundary response
        return "I'm here to support you respectfully. Let's keep things professional and safe. Would you like me to help you with any AAAO Go service?"
    
    def get_zone_info(self, zone: int) -> Dict[str, Any]:
        """
        Get information about a specific personality zone.
        """
        zone_info = {
            1: {
                "name": "Professional & Business-Oriented",
                "style": "Confident, Clear, Professional, Supportive",
                "emoji": "🟢",
                "description": "Business inquiries, service questions, earning information"
            },
            2: {
                "name": "Curious & General Questions",
                "style": "Friendly, Light-hearted, Informative",
                "emoji": "🟡",
                "description": "Brand questions, general curiosity, mixed interest topics"
            },
            3: {
                "name": "Personal, Emotional, or Borderline",
                "style": "Playfully Firm, Safe, Respectful",
                "emoji": "🛑",
                "description": "Personal questions, romantic advances, emotional content"
            },
            4: {
                "name": "Rude, Harsh, Inappropriate or Aggressive",
                "style": "Calm, Protective, Boundary-setting",
                "emoji": "❗",
                "description": "Aggressive behavior, inappropriate content, rude language"
            }
        }
        
        return zone_info.get(zone, {})
    
    def _get_time_of_day_greeting(self) -> str:
        """
        Get appropriate greeting based on current time of day.
        """
        current_hour = datetime.now().hour
        
        if 5 <= current_hour < 12:
            return "Good morning"
        elif 12 <= current_hour < 17:
            return "Good afternoon"
        elif 17 <= current_hour < 22:
            return "Good evening"
        else:
            return "Hello"  # Late night/early morning

# Global instance
personality_handler = PersonalityHandler()

def classify_and_style_response(message: str, reply: str, user_name: str = None) -> Tuple[str, int, Dict[str, Any]]:
    """
    Convenience function to classify message and apply appropriate styling.
    
    Returns:
        Tuple of (styled_reply, zone_number, zone_info)
    """
    zone = personality_handler.classify_message(message)
    is_greeting = personality_handler.is_greeting(message)
    styled_reply = personality_handler.apply_personality_style(reply, zone, user_name, is_greeting)
    zone_info = personality_handler.get_zone_info(zone)
    
    return styled_reply, zone, zone_info