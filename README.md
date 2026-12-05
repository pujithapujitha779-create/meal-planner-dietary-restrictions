
# AI Meal Recommendation - Prototype

This is a simple, self-contained prototype of an **AI Meal Recommendation** app.
It demonstrates the end-to-end flow:
- upload a food image
- enter dietary preferences (diet type, allergies, calorie target)
- app performs a **simple heuristic analysis** on the image and nutrition
- app returns an evaluation and suggestions

**Important:** This is a prototype with simple heuristics, not a production nutrition model.
You can replace the heuristics with ML models or nutrition APIs later.

## How to run (locally)

1. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate   # macOS / Linux
   venv\Scripts\activate    # Windows PowerShell
   ```

2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:
   ```bash
   python app.py
   ```

4. Open `http://127.0.0.1:5000` in your browser.

## Project structure

- app.py            -> Flask app
- food_db.json      -> sample food database (small)
- templates/        -> HTML templates (index and result)
- static/sample_images/ -> place sample food images here (optional)
- static/uploads/   -> uploaded images are stored here at runtime
- requirements.txt
- README.md

## Next steps / Improvements
- Integrate a proper food recognition model (e.g., MobileNet trained on food images)
- Use a nutrition API (Edamam, Nutritionix) for accurate macros and ingredients
- Add user accounts and history
- Improve UX and add portion size estimation
