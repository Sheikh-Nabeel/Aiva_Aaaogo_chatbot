
import re
from rapidfuzz import process, fuzz
from autocorrect import Speller

spell = Speller(lang='en')

WHITELIST = set([
    'AAAO','AIVA','KYC','DDR','CRR','BBR','HLR','UAE','PKR','AED','USD','Go',
    'AAAOGo','AAAO-Go','WhatsApp','Telegram','OTP','KPI','API'
])

def normalize(text: str) -> str:
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    text = text.replace("\u200b", "")  # zero-width
    text = re.sub(r"[\u2018\u2019]", "'", text)  # smart quotes to straight
    return text

def safe_autocorrect(text: str) -> str:
    words = re.findall(r"[A-Za-z']+|[^A-Za-z\s]", text)
    corrected = []
    for w in words:
        if not re.fullmatch(r"[A-Za-z']+", w):
            corrected.append(w)
            continue
        if w in WHITELIST or w.upper() in WHITELIST:
            corrected.append(w)
            continue
        if len(w) <= 3:
            corrected.append(w)
            continue
        cw = spell(w)
        corrected.append(cw)
    joined = "".join([ (" " + t) if re.fullmatch(r"[A-Za-z']+", t) else t for t in corrected ]).strip()
    joined = re.sub(r"\s+", " ", joined)
    return joined

def fuzzy_best_match(query: str, candidates: list, limit=3, score_cutoff=70):
    results = process.extract(
        query, candidates, scorer=fuzz.WRatio, limit=limit, score_cutoff=score_cutoff
    )
    return results  # list of tuples: (candidate, score, idx)

def enhanced_fuzzy_match(query: str, candidates: list, limit=5, strict_cutoff=80, relaxed_cutoff=50):
    """
    Enhanced fuzzy matching with multiple score thresholds for better question handling
    """
    # First try strict matching for exact questions
    strict_results = process.extract(
        query, candidates, scorer=fuzz.WRatio, limit=limit, score_cutoff=strict_cutoff
    )
    
    if strict_results:
        return strict_results, "strict"
    
    # If no strict matches, try relaxed matching for general questions and spelling errors
    relaxed_results = process.extract(
        query, candidates, scorer=fuzz.WRatio, limit=limit, score_cutoff=relaxed_cutoff
    )
    
    if relaxed_results:
        return relaxed_results, "relaxed"
    
    # Try partial ratio for very different phrasings
    partial_results = process.extract(
        query, candidates, scorer=fuzz.partial_ratio, limit=limit, score_cutoff=relaxed_cutoff
    )
    
    if partial_results:
        return partial_results, "partial"
    
    return [], "none"

def extract_keywords(text: str) -> list:
    """
    Extract important keywords from user query for better matching
    """
    # Remove common words and focus on meaningful terms
    stop_words = {'the', 'is', 'are', 'was', 'were', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'how', 'what', 'where', 'when', 'why', 'who', 'can', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'my', 'your', 'his', 'her', 'its', 'our', 'their'}
    
    words = re.findall(r'\b\w+\b', text.lower())
    keywords = [word for word in words if word not in stop_words and len(word) > 2]
    return keywords

def is_greeting(query: str) -> bool:
    """
    Check if the query is a greeting that shouldn't be matched to FAQ questions
    Handles greetings with names or additional text like 'Hello John' or 'Hi there'
    """
    greeting_patterns = [
        # Simple greetings (exact match)
        r'^(hi|hello|hey|hiya|howdy)\s*$',
        r'^(good\s+(morning|afternoon|evening|night))\s*$',
        r'^(greetings?)\s*$',
        r'^(salaam|salam)\s*$',
        r'^(peace)\s*$',
        # Greetings with names or additional words
        r'^(hi|hello|hey|hiya|howdy)\s+\w+.*$',
        r'^(good\s+(morning|afternoon|evening|night))\s+\w+.*$',
        r'^(greetings?)\s+\w+.*$'
    ]
    
    query_clean = query.lower().strip()
    
    # Also check if the query starts with a greeting word and is short (likely a greeting)
    greeting_words = ['hi', 'hello', 'hey', 'hiya', 'howdy', 'greetings', 'greeting', 'salaam', 'salam']
    words = query_clean.split()
    
    if len(words) <= 3 and words[0] in greeting_words:
        return True
    
    # Check against patterns
    for pattern in greeting_patterns:
        if re.match(pattern, query_clean):
            return True
    
    return False

def smart_question_match(query: str, candidates: list) -> tuple:
    """
    Smart question matching that handles general questions and spelling errors better
    """
    # Check if it's a simple greeting first
    if is_greeting(query):
        return [], "greeting"
    
    # Extract keywords from query
    query_keywords = extract_keywords(query)
    
    if not query_keywords:
        return [], "no_keywords"
    
    # Create keyword-based search strings
    keyword_query = " ".join(query_keywords)
    
    # Try different matching strategies with higher thresholds for better accuracy
    strategies = [
        (query, fuzz.WRatio, 85, "exact"),
        (query, fuzz.WRatio, 70, "fuzzy"),
        (keyword_query, fuzz.WRatio, 75, "keyword"),
        (query, fuzz.partial_ratio, 70, "partial"),
        (keyword_query, fuzz.partial_ratio, 60, "keyword_partial")
    ]
    
    for search_text, scorer, threshold, strategy_name in strategies:
        results = process.extract(
            search_text, candidates, scorer=scorer, limit=5, score_cutoff=threshold
        )
        if results:
            return results, strategy_name
    
    return [], "no_match"
