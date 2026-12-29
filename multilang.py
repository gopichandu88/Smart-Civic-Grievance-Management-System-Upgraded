"""Keyword detection for Tamil, Telugu and Hindi complaints."""
import ai

WORDS = {
    "Drainage": ["கழிவுநீர்", "சாக்கடை", "మురుగు", "డ్రైనేజీ", "नाली", "सीवर"],
    "Streetlight": ["தெருவிளக்கு", "వీధి దీపం", "स्ट्रीट लाइट"],
    "Roads": ["சாலை", "பள்ளம்", "రోడ్డు", "గుంత", "सड़क", "गड्ढा"],
    "Garbage": ["குப்பை", "చెత్త", "कचरा", "कूड़ा"],
    "Water": ["தண்ணீர்", "குடிநீர்", "నీరు", "నీళ్ళు", "पानी"],
    "Electricity": ["மின்சாரம்", "மின்வெட்டு", "కరెంట్", "విద్యుత్", "बिजली"],
    "Stray Animals": ["நாய்", "மாடு", "కుక్క", "कुत्ता", "आवारा"],
    "Public Toilets": ["கழிப்பறை", "మరుగుదొడ్డి", "शौचालय"],
    "Parks and Trees": ["மரம்", "பூங்கா", "చెట్టు", "పార్క్", "पेड़", "पार्क"],
    "Traffic": ["போக்குவரத்து", "ట్రాఫిక్", "ट्रैफिक", "यातायात"],
    "Mosquitoes and Health": ["கொசு", "டெங்கு", "దోమ", "డెంగ్యూ", "मच्छर", "डेंगू"],
    "Noise and Pollution": ["சத்தம்", "புகை", "శబ్దం", "పొగ", "शोर", "धुआं"],
}
HIGH = ["விபத்து", "தீப்பிடி", "டெங்கு", "డెంగ్యూ", "ప్రమాదం", "दुर्घटना", "आग लगी", "डेंगू"]
english_classify, english_urgency = ai.classify, ai.urgency


def indian(text):
    return any("\u0900" <= ch <= "\u0d7f" for ch in text)


def detect_language(text):
    if any("\u0c00" <= ch <= "\u0c7f" for ch in text):
        return "Telugu (తెలుగు)"
    if any("\u0b80" <= ch <= "\u0bff" for ch in text):
        return "Tamil (தமிழ்)"
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "Hindi (हिन्दी)"
    return "English"


def classify(text):
    if not indian(text):
        return english_classify(text)
    for name, words in WORDS.items():
        if any(w in text for w in words):
            return name, 0.6            # fixed value: this is a keyword match
    return "Roads", 0.0                 # unknown: asks the admin to check


def urgency(text):
    if not indian(text):
        return english_urgency(text)
    return "High" if any(w in text for w in HIGH) else "Medium"


def register(app, db):
    ai.classify, ai.urgency = classify, urgency