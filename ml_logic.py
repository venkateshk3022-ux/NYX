from transformers import pipeline

print("Loading AI Models... This might take a minute on the first run.")
aspect_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
sentiment_analyzer = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")

def analyze_reviews(reviews_list):
    aspect_labels = ["performance", "build quality", "price", "storage capacity", "appearance"]
    
    top_aspects = []
    pros = []
    cons = []
    
    for text in reviews_list[:5]:
        text = text.strip()
        if not text: continue

        # Extract Aspect
        aspect_res = aspect_classifier(text, aspect_labels)
        best_aspect = aspect_res['labels'][0]
        
        # Extract Sentiment
        sent_res = sentiment_analyzer(text)[0]
        sentiment_label = sent_res['label'] 
        
        # FIX: Keep the score as a pure decimal (e.g., 0.985) for the frontend
        raw_score = float(sent_res['score'])
        
        top_aspects.append({
            "aspect": best_aspect,
            "sentiment": sentiment_label,
            "score": raw_score, # Pure float, no '%' strings!
            "reviewCount": 1    # Ensure review count exists
        })
        
        short_evidence = (text[:120] + '...') if len(text) > 120 else text
        
        if sentiment_label == "POSITIVE":
            pros.append({"text": f"High {best_aspect}", "evidence": short_evidence})
        else:
            cons.append({"text": f"Issue with {best_aspect}", "evidence": short_evidence})
            
    return top_aspects, pros, cons