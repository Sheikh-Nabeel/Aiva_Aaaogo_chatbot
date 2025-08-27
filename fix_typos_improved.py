import json
import re

def fix_spacing_errors(text):
    """Fix common spacing errors in text with comprehensive patterns"""
    if not isinstance(text, str):
        return text
    
    # First, handle specific broken words that appear frequently
    specific_fixes = [
        # Common broken words - exact matches
        ('Who ar e you', 'Who are you'),
        ('Ho w do I', 'How do I'),
        ('Wha t mak es', 'What makes'),
        ('Wha t if', 'What if'),
        ('Wha t are', 'What are'),
        ('Wha t is', 'What is'),
        ('Wha t do', 'What do'),
        ('Wha t should', 'What should'),
        ('Wha t kind', 'What kind'),
        ('Wha t documen ts', 'What documents'),
        ('Wha t roles', 'What roles'),
        ('Wha t happens', 'What happens'),
        ('Wher e do I', 'Where do I'),
        ('Wher e is', 'Where is'),
        ('Can Is witch', 'Can I switch'),
        ('W ill My', 'Will My'),
        ('I alr eady', 'I already'),
        ('Oka y AIVA', 'Okay AIVA'),
        
        # Application specific terms
        ('AAAO Go', 'AAAO Go'),
        ('KY C', 'KYC'),
        ('Dashboar d', 'Dashboard'),
        ('Car eer', 'Career'),
        ('Rank ', 'Rank'),
        ('W allet', 'Wallet'),
        ('My W allet', 'My Wallet'),
        ('T eam T ree', 'Team Tree'),
        ('Dir ect List', 'Direct List'),
        ('Service Booking', 'Service Booking'),
        ('Notiﬁca tion', 'Notification'),
        ('ser vices', 'services'),
        ('documen ts', 'documents'),
        ('somewher e', 'somewhere'),
        ('main w ays', 'main ways'),
        ('t op', 'top'),
        ('ar ea', 'area'),
        ('m y', 'my'),
        ('g ood', 'good'),
        ('Mr .', 'Mr.'),
        ('st ar t', 'start'),
        ('mak es', 'makes'),
        ('her e', 'here'),
        ('ther e', 'there'),
        ('wher e', 'where'),
        ('ev ery', 'every'),
        ('ev en', 'even'),
        ('ov er', 'over'),
        ('und er', 'under'),
        ('aft er', 'after'),
        ('bef ore', 'before'),
        ('dur ing', 'during'),
        ('ab out', 'about'),
        ('bet ween', 'between'),
        ('thr ough', 'through'),
        ('with in', 'within'),
        ('with out', 'without'),
        
        # Common word fragments
        ('st ep', 'step'),
        ('st eps', 'steps'),
        ('st ay', 'stay'),
        ('st art', 'start'),
        ('st atus', 'status'),
        ('st ress', 'stress'),
        ('pr ofile', 'profile'),
        ('pr ovider', 'provider'),
        ('pr oviders', 'providers'),
        ('pr ogress', 'progress'),
        ('pr otected', 'protected'),
        ('pr essur e', 'pressure'),
        ('pr ocess', 'process'),
        ('tr ack', 'track'),
        ('tr acking', 'tracking'),
        ('tr ansf er', 'transfer'),
        ('tr aining', 'training'),
        ('tr avel', 'travel'),
        ('tr ips', 'trips'),
        ('gr ow', 'grow'),
        ('gr owing', 'growing'),
        ('gr eat', 'great'),
        ('gr oup', 'group'),
        ('fr om', 'from'),
        ('fr ee', 'free'),
        ('fr iendly', 'friendly'),
        ('br ing', 'bring'),
        ('cr edit', 'credit'),
        ('dr iver', 'driver'),
        ('dr iving', 'driving'),
        
        # Specific UI elements
        ('con trol', 'control'),
        ('con nect', 'connect'),
        ('con firm', 'confirm'),
        ('con versation', 'conversation'),
        ('acc ount', 'account'),
        ('acc ess', 'access'),
        ('acc ording', 'according'),
        ('app roval', 'approval'),
        ('app ly', 'apply'),
        ('app lication', 'application'),
        ('sup port', 'support'),
        ('sup er', 'super'),
        ('eas y', 'easy'),
        ('eas ily', 'easily'),
        ('sim ple', 'simple'),
        ('sim ply', 'simply'),
        ('qui ck', 'quick'),
        ('qui ckly', 'quickly'),
        ('fas t', 'fast'),
        ('saf e', 'safe'),
        ('saf ety', 'safety'),
        ('hel p', 'help'),
        ('hel pful', 'helpful'),
        ('gui de', 'guide'),
        ('gui ding', 'guiding'),
        ('lea d', 'lead'),
        ('lea der', 'leader'),
        ('lea ders', 'leaders'),
        ('lea dership', 'leadership'),
        ('tea m', 'team'),
        ('rea d', 'read'),
        ('rea dy', 'ready'),
        ('rea ch', 'reach'),
        ('rea son', 'reason'),
        ('rea l', 'real'),
        ('nea r', 'near'),
        ('nea rby', 'nearby'),
        ('cle ar', 'clear'),
        ('cle arly', 'clearly'),
        ('yea r', 'year'),
        ('yea rs', 'years'),
        
        # Numbers and time
        ('2 4', '24'),
        ('4 8', '48'),
        ('1 0', '10'),
        ('3 0', '30'),
        
        # Common phrases
        ('Let s', "Let's"),
        ('You re', "You're"),
        ('I ll', "I'll"),
        ('We ll', "We'll"),
        ('You ll', "You'll"),
        ('I m', "I'm"),
        ('You ve', "You've"),
        ('I ve', "I've"),
        ('We ve', "We've"),
        ('don t', "don't"),
        ('won t', "won't"),
        ('can t', "can't"),
        ('isn t', "isn't"),
        ('aren t', "aren't"),
        ('wasn t', "wasn't"),
        ('weren t', "weren't"),
        ('doesn t', "doesn't"),
        ('haven t', "haven't"),
        ('hasn t', "hasn't"),
        ('hadn t', "hadn't"),
        ('wouldn t', "wouldn't"),
        ('couldn t', "couldn't"),
        ('shouldn t', "shouldn't"),
        
        # Fix special characters
        ('ﬁ', 'fi'),
        ('ﬂ', 'fl'),
        ('ﬃ', 'ffi'),
        ('ﬄ', 'ffl'),
        ('ﬁnd', 'find'),
        ('ﬁll', 'fill'),
        ('ﬁrst', 'first'),
        ('ﬁnal', 'final'),
        ('ﬁnance', 'finance'),
        ('ﬁnancial', 'financial'),
        ('ﬁle', 'file'),
        ('ﬁx', 'fix'),
        ('ﬁlter', 'filter'),
        ('ﬂexible', 'flexible'),
        ('ﬂow', 'flow'),
        ('ﬂag', 'flag'),
    ]
    
    # Apply specific fixes first
    result = text
    for old, new in specific_fixes:
        result = result.replace(old, new)
    
    # Then apply regex patterns for remaining issues
    regex_fixes = [
        # Fix single letter followed by space and word
        (r'\b([a-zA-Z])\s+([a-z]{2,})\b', r'\1\2'),
        
        # Fix word fragments with spaces
        (r'\b([a-z]{2,})\s+([a-z]{1,3})\b', r'\1\2'),
        
        # Fix multiple spaces
        (r'\s{2,}', ' '),
        
        # Fix spacing around punctuation
        (r'\s+([,.!?;:])', r'\1'),
        (r'([,.!?;:])\s*([a-zA-Z])', r'\1 \2'),
        
        # Fix quotes with spaces
        (r'"\s+', '"'),
        (r'\s+"', '"'),
        (r'\'\s+', "'"),
        (r'\s+\'', "'"),
    ]
    
    for pattern, replacement in regex_fixes:
        result = re.sub(pattern, replacement, result)
    
    return result.strip()

def process_json_file(file_path):
    """Process the JSON file and fix all spacing errors"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Process each FAQ entry
        for faq in data:
            # Fix question text
            if 'question' in faq:
                faq['question'] = fix_spacing_errors(faq['question'])
            
            # Fix answer text
            if 'answer' in faq:
                faq['answer'] = fix_spacing_errors(faq['answer'])
        
        # Write back to file
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"Successfully fixed typos in {file_path}")
        return True
        
    except Exception as e:
        print(f"Error processing file: {e}")
        return False

if __name__ == "__main__":
    json_file_path = "data/aiva_faqs_extended.json"
    process_json_file(json_file_path)