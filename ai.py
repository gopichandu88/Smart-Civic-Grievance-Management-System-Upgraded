from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import make_pipeline

SAMPLES = {
    "Roads": "pothole on the road|road is damaged and broken|deep crack in street surface|road needs repair",
    "Garbage": "garbage not collected|dustbin is overflowing|trash dumped on street|waste smells bad",
    "Water": "no water supply today|drinking water pipe leaking|dirty water from tap|water pipeline burst",
    "Drainage": "drain is blocked|sewage overflowing|drainage water stagnant|sewer smell near house",
    "Streetlight": "street light not working|lamp post bulb broken|dark street at night|street lamp flickering",
    "Electricity": "power cut in our area|transformer sparking|electric wire hanging|voltage fluctuation",
    "Stray Animals": "stray dogs chasing people|cattle roaming on the street|dog bite complaint|stray animals are a nuisance",
    "Public Toilets": "public toilet is dirty|toilet has no water|public restroom is locked|bad smell from public toilet",
    "Parks and Trees": "tree has fallen|park is not maintained|tree branches need cutting|broken bench in the park",
    "Traffic": "traffic signal not working|vehicles parked illegally|heavy traffic jam at junction|zebra crossing is missing",
    "Mosquitoes and Health": "mosquito breeding in our area|need fogging for mosquitoes|dengue fever spreading|dead animal causing health risk",
    "Noise and Pollution": "loud speaker noise at night|smoke from burning waste|factory causing air pollution|construction noise disturbance",
}
texts = [t for group in SAMPLES.values() for t in group.split("|")]
labels = [name for name, group in SAMPLES.items() for _ in group.split("|")]
model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(C=10))
model.fit(texts, labels)


def classify(text):
    probabilities = model.predict_proba([text])[0]
    best = probabilities.argmax()
    return model.classes_[best], float(probabilities[best])


def top_categories(text, n=3):
    probabilities = model.predict_proba([text])[0]
    pairs = sorted(zip(model.classes_, probabilities), key=lambda p: p[1], reverse=True)[:n]
    return [{"category": name, "score": round(float(prob) * 100, 1)} for name, prob in pairs]


HIGH_KEYWORDS = (
    "accident", "deep pothole", "road collapsed", "burst", "no water", "dirty water",
    "contaminated", "sewage", "overflow", "flood", "spark", "live wire", "hanging",
    "fire", "injur", "dog bite", "dengue", "fallen",
)
MEDIUM_KEYWORDS = (
    "pothole", "road", "crack", "damaged", "broken", "leak", "water", "pipe",
    "drain", "block", "stagnant", "smell", "power cut", "signal", "mosquito", "stray",
)


def urgency(text):
    text = text.lower()
    if any(w in text for w in HIGH_KEYWORDS):
        return "High"
    if any(w in text for w in MEDIUM_KEYWORDS):
        return "Medium"
    return "Low"


def urgency_keywords(text):
    low = text.lower()
    hits = [w for w in HIGH_KEYWORDS if w in low]
    if hits:
        return "High", hits
    hits = [w for w in MEDIUM_KEYWORDS if w in low]
    if hits:
        return "Medium", hits
    return "Low", []


def similar_scored(text, old, threshold=0.35):
    if not old:
        return []
    matrix = TfidfVectorizer().fit_transform([text] + [d for _, d in old])
    scores = cosine_similarity(matrix[0], matrix[1:])[0]
    matches = [
        {"code": code, "description": desc, "score": round(float(score) * 100, 1)}
        for (code, desc), score in zip(old, scores)
        if score >= threshold
    ]
    return sorted(matches, key=lambda m: m["score"], reverse=True)


def similar(text, old, threshold=0.45):
    return [m["code"] for m in similar_scored(text, old, threshold=threshold)]