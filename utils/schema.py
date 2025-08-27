
import re

def infer_intent(text: str) -> str:
    """Enhanced keyword-based intent detection."""
    t = text.lower()
    
    if any(k in t for k in ["wallet", "balance", "my balance", "money", "funds"]):
        return 'wallet_balance'
    
    if any(k in t for k in ["earnings", "income", "month total", "this month", "earned"]):
        return 'monthly_earnings'
    
    if any(k in t for k in ["booking status", "order status", "ride status", "service status", "booking", "ride", "trip"]):
        return 'booking_status'
    
    if any(k in t for k in ["profile", "account", "info", "details", "name", "email", "kyc"]):
        return 'profile_info'
    
    if any(k in t for k in ["referral", "sponsor", "refer", "invite", "level", "tree"]):
        return 'referral_info'
    
    if any(k in t for k in ["driver", "nearby", "available", "location"]):
        return 'driver_search'
    
    return 'general'
