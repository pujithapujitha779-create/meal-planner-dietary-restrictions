
from flask import Flask, render_template, request, redirect, url_for
import os
import json
from PIL import Image
import io
import math

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Load sample food database
with open('food_db.json', 'r') as f:
    FOOD_DB = json.load(f)

def analyze_image_simple(img_path):
    """
    Simple heuristic 'recognizer':
    1. If filename matches a key in FOOD_DB, return that entry.
    2. Otherwise compute average color and guess a food category:
       - very green -> salad/vegetables
       - very white/bright -> rice/bread
       - very brown/dark -> fried/meat
       - else -> unknown
    Returns a dict with 'name' and nutrition approximations.
    """
    fname = os.path.basename(img_path).lower()
    for key, val in FOOD_DB.items():
        if key in fname:
            return val

    # fallback: color heuristic
    try:
        img = Image.open(img_path).convert('RGB').resize((200,200))
        pixels = list(img.getdata())
        r = sum(p[0] for p in pixels)/len(pixels)
        g = sum(p[1] for p in pixels)/len(pixels)
        b = sum(p[2] for p in pixels)/len(pixels)
        avg = (r+g+b)/3
        # compute green dominance
        green_dom = g - max(r,b)
        if green_dom > 20:
            name = "Mixed Salad"
            nutrition = {"calories":150, "carbs":10, "protein":5, "fat":10}
        elif avg > 180:
            name = "White Rice / Bread"
            nutrition = {"calories":350, "carbs":75, "protein":6, "fat":2}
        elif (r>100 and g>60 and b<70) or avg < 120:
            name = "Fried / Rich Meal"
            nutrition = {"calories":600, "carbs":50, "protein":25, "fat":30}
        else:
            name = "Mixed Dish"
            nutrition = {"calories":400, "carbs":40, "protein":20, "fat":15}
    except Exception as e:
        name = "Unknown Dish"
        nutrition = {"calories":300, "carbs":35, "protein":10, "fat":10}

    return {"name": name, "nutrition": nutrition, "ingredients": ["unknown"]}

def evaluate_against_user(nutrition, user):
    """
    Simple rule-based evaluation:
    - Check allergies vs ingredients (if known)
    - Check calorie target and weight goal
    - Check diet type compatibility (very basic)
    Returns: verdict string, score (1-5), and suggestions list.
    """
    suggestions = []
    score = 3

    # Allergies
    contains_allergen = False
    allergens_found = []
    food_ing = user.get("detected_ingredients", [])  # if available
    for al in user.get("allergies", []):
        for ing in food_ing:
            if al.lower() in ing.lower():
                contains_allergen = True
                allergens_found.append(al)
    if contains_allergen:
        verdict = f"Not safe: contains {', '.join(allergens_found)}"
        score = 1
        suggestions.append("Avoid this dish due to allergy risk.")
        return verdict, score, suggestions

    # Diet type (very simple checks)
    diet = user.get("diet_type","").lower()
    name = nutrition.get("name","").lower() if isinstance(nutrition, dict) and "name" in nutrition else ""
    cal = nutrition.get("calories", None) if isinstance(nutrition, dict) else nutrition.get("nutrition",{}).get("calories", None)
    # If user is on keto and carbs high
    carbs = nutrition.get("carbs", 0) if isinstance(nutrition, dict) else nutrition.get("nutrition",{}).get("carbs", 0)
    if diet == "keto" and carbs > 20:
        suggestions.append("High in carbs — not suitable for keto. Replace rice with cauliflower rice or add more fats + protein.")
        score = min(score, 2)
    if diet in ["vegetarian","vegan"]:
        # Check if known meat words appear
        meat_words = ["chicken","beef","pork","fish","meat"]
        if any(m in name for m in meat_words):
            suggestions.append("Contains meat — not suitable for vegetarian/vegan diets.")
            score = min(score, 2)

    # Calories vs target
    try:
        cal_target = int(user.get("calorie_target", 0))
    except:
        cal_target = None
    if cal_target and cal:
        # simple rule: if meal > 40% of daily target -> high
        if cal > 0.4 * cal_target:
            suggestions.append("This meal is high in calories relative to your daily target.")
            score = min(score, 2)

    # Healthier swaps
    if cal and cal > 500:
        suggestions.append("Consider reducing portion size or swapping fried items for grilled/steamed versions.")
        score = min(score, 3)

    if not suggestions:
        suggestions.append("Looks ok. Keep portions moderate and balance with vegetables or protein as per your goals.")
        score = max(score, 4)

    verdict = "OK" if score >= 3 else "Not Recommended"
    return verdict, score, suggestions

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # Save uploaded image
        f = request.files.get('food_image')
        if not f:
            return redirect(request.url)
        filename = f.filename
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        f.save(save_path)

        # Build user profile from form
        user = {
            "diet_type": request.form.get('diet_type',''),
            "allergies": [a.strip() for a in request.form.get('allergies','').split(',') if a.strip()],
            "weight_goal": request.form.get('weight_goal',''),
            "calorie_target": request.form.get('calorie_target',''),
        }

        # Recognize / analyze image (simple)
        food_info = analyze_image_simple(save_path)
        # Pack nutrition in consistent format
        if 'nutrition' in food_info:
            nutrition = {'name': food_info.get('name','Unknown Dish')}
            nutrition.update(food_info.get('nutrition', {}))
        else:
            nutrition = food_info

        # Attach detected ingredients if available
        user['detected_ingredients'] = food_info.get('ingredients',[])

        verdict, score, suggestions = evaluate_against_user(nutrition, user)

        return render_template('result.html',
                               filename=filename,
                               nutrition=nutrition,
                               verdict=verdict,
                               score=score,
                               suggestions=suggestions,
                               user=user)
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
