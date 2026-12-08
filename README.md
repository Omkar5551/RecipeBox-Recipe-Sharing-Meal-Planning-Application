# RecipeBox – Recipe Sharing & Meal Planning Application

**RecipeBox** is a web-based recipe sharing and meal planning application developed using **Python (Flask)** and **SQLite**. It enables users to create accounts, log in securely, explore and add recipes, save favorites, plan weekly meals, manage shopping lists, and leave reviews and ratings.

> 📄 **Project Report:** [View FIP436 Project Report (PDF)](Report_Project_FIP436.pdf)

---

## ✨ Key Features

- **User Authentication:** Secure signup, login, and logout with password hashing via **Werkzeug**.
- **Recipe Catalog & Discovery:** Browse 50+ recipes with images, cooking time, serving size, difficulty level, ingredients, step-by-step instructions, and nutritional information.
- **Search, Filter & Sort:** Filter recipes by category (e.g., Breakfast, Dessert, Healthy, Non-Veg, Salad, Snack, Soup, Vegan, Vegetarian), cuisine, and difficulty, or search and sort recipes.
- **Add & Manage Recipes (CRUD):** Upload recipe images (PNG, JPG, GIF up to 16MB via Pillow) and create/manage recipes.
- **Saved Recipes:** Bookmark favorite recipes for quick access.
- **Weekly Meal Planner:** Assign recipes to days and meal slots (Breakfast, Lunch, Dinner, Snack) with optional notes.
- **Shopping List:** View ingredients aggregated from your meal plan alongside custom shopping items.
- **Reviews, Ratings & User Profile:** Rate/review recipes and view user stats (my recipes, saved recipes, reviews).

---

## 🛠️ Tech Stack & Tools

- **Backend:** Python, Flask
- **Database:** SQLite (`recipebox.db`)
- **Frontend:** HTML, CSS, Jinja Templates
- **Security & Media:** Werkzeug (password hashing), Pillow / PIL (image handling)
- **Tools:** Visual Studio Code, Git & GitHub, Web Browser (Chrome / Edge / Firefox)

---

## 📁 Project Structure

```text
RecipeBox/
├── app.py
├── delete_db.py
├── recipebox.db
├── requirements.txt
├── templates/
├── static/
└── uploads/
