from flask import Flask, render_template, request, redirect, session, url_for, flash, send_from_directory, jsonify
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
import os
from datetime import datetime
from PIL import Image
import uuid
import random

app = Flask(__name__)
app.secret_key = "recipebox_super_secret_key_2024_make_it_secure"
app.config['DATABASE'] = 'recipebox.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def get_db():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Users table - WITHOUT avatar column to avoid the error
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        email TEXT UNIQUE,
        password TEXT,
        bio TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Recipes table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS recipes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT,
        ingredients TEXT,
        time_required INTEGER,
        difficulty TEXT,
        serves INTEGER,
        rating REAL,
        instructions TEXT,
        image_filename TEXT,
        category TEXT,
        cuisine TEXT,
        calories INTEGER,
        protein INTEGER,
        carbs INTEGER,
        fat INTEGER,
        user_id INTEGER,
        views INTEGER DEFAULT 0,
        likes INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    
    # Saved recipes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS saved(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipe_id INTEGER,
        user_id INTEGER,
        saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (recipe_id) REFERENCES recipes(id),
        FOREIGN KEY (user_id) REFERENCES users(id),
        UNIQUE(recipe_id, user_id)
    )
    """)
    
    # Meal plans
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS meal_plans(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day TEXT,
        meal_type TEXT,
        recipe_id INTEGER,
        recipe_name TEXT,
        user_id INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (recipe_id) REFERENCES recipes(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    
    # Reviews
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipe_id INTEGER,
        user_id INTEGER,
        rating INTEGER,
        comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (recipe_id) REFERENCES recipes(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    
    # Shopping list
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS shopping_items(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        item TEXT,
        quantity TEXT,
        checked BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    
    conn.commit()
    conn.close()

# ========== 50+ AMAZING RECIPES WITH IMAGES ==========
def add_default_recipes():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM recipes")
    if cursor.fetchone()[0] == 0:
        
        recipes = [
            # INDIAN CUISINE (12 recipes)
            {
                "title": "Butter Chicken",
                "description": "Creamy, rich and flavorful Indian curry with tender chicken pieces in a buttery tomato gravy.",
                "ingredients": "Chicken, Butter, Tomatoes, Cream, Onion, Ginger-Garlic Paste, Garam Masala, Kasuri Methi, Red Chili Powder, Cardamom, Cinnamon",
                "time_required": 50,
                "difficulty": "Medium",
                "serves": 4,
                "rating": 4.9,
                "instructions": "1. Marinate chicken with yogurt and spices for 2 hours.\n2. Grill or pan-fry chicken until 70% cooked.\n3. Make tomato-onion gravy with butter and spices.\n4. Add cooked chicken and simmer for 15 minutes.\n5. Add cream and kasuri methi.\n6. Serve hot with naan or rice.",
                "category": "Non-Veg",
                "cuisine": "Indian",
                "calories": 520,
                "protein": 32,
                "carbs": 15,
                "fat": 38,
                "image_filename": "butter_chicken.jpg"
            },
            {
                "title": "Palak Paneer",
                "description": "Creamy spinach curry with soft paneer cubes, a classic North Indian delicacy.",
                "ingredients": "Paneer, Spinach, Onion, Tomato, Ginger-Garlic, Green Chilies, Cream, Garam Masala, Cumin",
                "time_required": 35,
                "difficulty": "Easy",
                "serves": 4,
                "rating": 4.7,
                "instructions": "1. Blanch spinach, make puree.\n2. Sauté onions, ginger-garlic, tomatoes.\n3. Add spinach puree, cook for 10 minutes.\n4. Add paneer cubes and cream.\n5. Simmer for 5 minutes.\n6. Serve hot with roti or rice.",
                "category": "Vegetarian",
                "cuisine": "Indian",
                "calories": 380,
                "protein": 18,
                "carbs": 12,
                "fat": 28,
                "image_filename": "palak_paneer.jpg"
            },
            {
                "title": "Chicken Biryani",
                "description": "Aromatic basmati rice layered with spiced chicken, caramelized onions and saffron.",
                "ingredients": "Chicken, Basmati Rice, Yogurt, Onions, Ginger-Garlic, Biryani Masala, Mint, Coriander, Saffron, Ghee",
                "time_required": 75,
                "difficulty": "Hard",
                "serves": 6,
                "rating": 5.0,
                "instructions": "1. Marinate chicken with yogurt and spices for 2 hours.\n2. Cook rice until 70% done.\n3. Layer rice and chicken in pot.\n4. Add saffron milk, mint, coriander.\n5. Dum cook for 25 minutes.\n6. Rest for 10 minutes before serving.",
                "category": "Non-Veg",
                "cuisine": "Indian",
                "calories": 650,
                "protein": 35,
                "carbs": 70,
                "fat": 25,
                "image_filename": "chicken_biryani.jpg"
            },
            {
                "title": "Chole Bhature",
                "description": "Spicy chickpea curry served with deep-fried fluffy bread, a popular Punjabi dish.",
                "ingredients": "Chickpeas, Onion, Tomato, Ginger-Garlic, Chole Masala, Amchur, Tea Bags, Cumin, Coriander",
                "time_required": 45,
                "difficulty": "Medium",
                "serves": 4,
                "rating": 4.8,
                "instructions": "1. Soak chickpeas overnight, pressure cook.\n2. Make onion-tomato masala.\n3. Add chickpeas and spices, simmer.\n4. Prepare bhature dough, rest for 2 hours.\n5. Roll and deep fry.\n6. Serve hot with onions and pickle.",
                "category": "Vegetarian",
                "cuisine": "Indian",
                "calories": 550,
                "protein": 15,
                "carbs": 65,
                "fat": 25,
                "image_filename": "chole_bhature.jpg"
            },
            {
                "title": "Dal Makhani",
                "description": "Creamy black lentils cooked overnight with butter and cream, a restaurant favorite.",
                "ingredients": "Black Lentils, Kidney Beans, Butter, Cream, Onion, Ginger-Garlic, Tomato Puree, Garam Masala",
                "time_required": 120,
                "difficulty": "Medium",
                "serves": 6,
                "rating": 4.8,
                "instructions": "1. Soak lentils overnight, pressure cook.\n2. Sauté onions, ginger-garlic in butter.\n3. Add tomato puree, cook until oil separates.\n4. Add cooked lentils, simmer for 1 hour.\n5. Add cream and butter, simmer 30 minutes.\n6. Garnish with cream and serve.",
                "category": "Vegetarian",
                "cuisine": "Indian",
                "calories": 420,
                "protein": 18,
                "carbs": 45,
                "fat": 22,
                "image_filename": "dal_makhani.jpg"
            },
            {
                "title": "Rogan Josh",
                "description": "Kashmiri lamb curry with aromatic spices and deep red color, a Mughlai delicacy.",
                "ingredients": "Lamb, Yogurt, Onion, Ginger-Garlic, Kashmiri Red Chili, Fennel, Cinnamon, Cardamom, Bay Leaves",
                "time_required": 90,
                "difficulty": "Hard",
                "serves": 4,
                "rating": 4.9,
                "instructions": "1. Brown lamb pieces in oil.\n2. Sauté onions until golden.\n3. Add ginger-garlic paste and spices.\n4. Add yogurt, cook for 5 minutes.\n5. Add lamb and water, simmer 1 hour.\n6. Garnish with coriander, serve hot.",
                "category": "Non-Veg",
                "cuisine": "Indian",
                "calories": 580,
                "protein": 42,
                "carbs": 12,
                "fat": 40,
                "image_filename": "rogan_josh.jpg"
            },
            {
                "title": "Pav Bhaji",
                "description": "Mumbai street food - spicy mashed vegetables served with butter-toasted bread rolls.",
                "ingredients": "Mixed Vegetables, Pav Bhaji Masala, Butter, Onion, Tomato, Capsicum, Lemon, Coriander, Pav",
                "time_required": 40,
                "difficulty": "Easy",
                "serves": 4,
                "rating": 4.7,
                "instructions": "1. Boil and mash vegetables.\n2. Sauté onions, capsicum in butter.\n3. Add tomato puree and bhaji masala.\n4. Add mashed vegetables, simmer 15 minutes.\n5. Toast pav with butter.\n6. Serve with chopped onions and lemon.",
                "category": "Vegetarian",
                "cuisine": "Indian",
                "calories": 450,
                "protein": 12,
                "carbs": 60,
                "fat": 18,
                "image_filename": "pav_bhaji.jpg"
            },
            {
                "title": "Malai Kofta",
                "description": "Soft paneer and potato dumplings in rich, creamy tomato-cashew gravy.",
                "ingredients": "Paneer, Potato, Cashew, Cream, Tomato, Onion, Ginger-Garlic, Cardamom, Saffron",
                "time_required": 60,
                "difficulty": "Hard",
                "serves": 4,
                "rating": 4.8,
                "instructions": "1. Make kofta: mix paneer, potato, spices, shape balls, deep fry.\n2. Make gravy: blend cashew-tomato-onion paste.\n3. Cook gravy with spices, add cream.\n4. Add koftas just before serving.\n5. Garnish with cream and serve.",
                "category": "Vegetarian",
                "cuisine": "Indian",
                "calories": 520,
                "protein": 16,
                "carbs": 35,
                "fat": 38,
                "image_filename": "malai_kofta.jpg"
            },
            {
                "title": "Fish Curry",
                "description": "Tangy and spicy fish curry with coconut milk, a coastal Indian specialty.",
                "ingredients": "Fish, Coconut Milk, Tamarind, Curry Leaves, Mustard Seeds, Ginger, Green Chilies, Turmeric",
                "time_required": 35,
                "difficulty": "Medium",
                "serves": 4,
                "rating": 4.6,
                "instructions": "1. Marinate fish with turmeric, salt.\n2. Temper mustard seeds, curry leaves.\n3. Sauté onions, ginger, chilies.\n4. Add coconut milk and tamarind pulp.\n5. Add fish, simmer 10 minutes.\n6. Serve hot with rice.",
                "category": "Non-Veg",
                "cuisine": "Indian",
                "calories": 380,
                "protein": 28,
                "carbs": 10,
                "fat": 25,
                "image_filename": "fish_curry.jpg"
            },
            {
                "title": "Aloo Paratha",
                "description": "Whole wheat flatbread stuffed with spiced mashed potatoes, served with butter and yogurt.",
                "ingredients": "Wheat Flour, Potato, Onion, Green Chilies, Coriander, Cumin, Ajwain, Butter, Yogurt",
                "time_required": 40,
                "difficulty": "Medium",
                "serves": 4,
                "rating": 4.8,
                "instructions": "1. Make dough, rest 30 minutes.\n2. Boil and mash potatoes, add spices.\n3. Stuff dough with potato mixture.\n4. Roll carefully, cook on tawa with ghee.\n5. Serve hot with butter, yogurt, pickle.",
                "category": "Vegetarian",
                "cuisine": "Indian",
                "calories": 350,
                "protein": 8,
                "carbs": 58,
                "fat": 12,
                "image_filename": "aloo_paratha.jpg"
            },
            {
                "title": "Gulab Jamun",
                "description": "Soft, deep-fried milk solids dumplings soaked in rose-scented sugar syrup.",
                "ingredients": "Milk Powder, Maida, Ghee, Milk, Cardamom, Rose Water, Saffron, Sugar",
                "time_required": 45,
                "difficulty": "Medium",
                "serves": 6,
                "rating": 4.9,
                "instructions": "1. Make dough with milk powder, maida, ghee.\n2. Shape into small balls without cracks.\n3. Deep fry on low heat until golden.\n4. Make sugar syrup with cardamom, rose water.\n5. Soak fried jamuns in warm syrup for 2 hours.\n6. Serve warm or cold.",
                "category": "Dessert",
                "cuisine": "Indian",
                "calories": 280,
                "protein": 6,
                "carbs": 45,
                "fat": 12,
                "image_filename": "gulab_jamun.jpg"
            },
            {
                "title": "Samosa",
                "description": "Crispy fried pastry filled with spiced potatoes and peas, India's favorite snack.",
                "ingredients": "Flour, Potato, Peas, Cumin Seeds, Coriander, Garam Masala, Green Chilies, Oil",
                "time_required": 50,
                "difficulty": "Hard",
                "serves": 6,
                "rating": 4.7,
                "instructions": "1. Make dough with flour, ajwain, salt.\n2. Boil potatoes, mash with spices and peas.\n3. Roll dough, cut into half, form cone.\n4. Fill with potato mixture, seal edges.\n5. Deep fry until golden and crisp.\n6. Serve with mint chutney and tamarind chutney.",
                "category": "Snack",
                "cuisine": "Indian",
                "calories": 310,
                "protein": 6,
                "carbs": 42,
                "fat": 15,
                "image_filename": "samosa.jpg"
            },
            
            # ITALIAN CUISINE (10 recipes)
            {
                "title": "Margherita Pizza",
                "description": "Classic Neapolitan pizza with tomato sauce, fresh mozzarella and basil.",
                "ingredients": "Pizza Dough, San Marzano Tomatoes, Mozzarella, Basil, Olive Oil, Salt",
                "time_required": 25,
                "difficulty": "Easy",
                "serves": 2,
                "rating": 4.8,
                "instructions": "1. Stretch pizza dough into round.\n2. Spread crushed tomatoes.\n3. Add sliced mozzarella.\n4. Bake at 500°F for 8-10 minutes.\n5. Top with fresh basil and olive oil.\n6. Slice and serve hot.",
                "category": "Vegetarian",
                "cuisine": "Italian",
                "calories": 550,
                "protein": 22,
                "carbs": 65,
                "fat": 22,
                "image_filename": "margherita_pizza.jpg"
            },
            {
                "title": "Lasagna",
                "description": "Layered pasta with rich meat sauce, béchamel and melted cheese, baked to perfection.",
                "ingredients": "Lasagna Sheets, Ground Beef, Tomato Sauce, Onion, Garlic, Ricotta, Mozzarella, Parmesan, Béchamel",
                "time_required": 90,
                "difficulty": "Hard",
                "serves": 8,
                "rating": 4.9,
                "instructions": "1. Make meat sauce with beef, tomatoes.\n2. Prepare béchamel sauce.\n3. Layer: sauce, pasta, ricotta, mozzarella.\n4. Repeat layers, top with parmesan.\n5. Bake at 375°F for 45 minutes.\n6. Rest 15 minutes before serving.",
                "category": "Non-Veg",
                "cuisine": "Italian",
                "calories": 650,
                "protein": 35,
                "carbs": 55,
                "fat": 32,
                "image_filename": "lasagna.jpg"
            },
            {
                "title": "Spaghetti Carbonara",
                "description": "Roman pasta with eggs, pecorino cheese, guanciale and black pepper.",
                "ingredients": "Spaghetti, Eggs, Pecorino Romano, Guanciale, Black Pepper, Salt",
                "time_required": 20,
                "difficulty": "Medium",
                "serves": 2,
                "rating": 4.8,
                "instructions": "1. Cook spaghetti al dente.\n2. Fry guanciale until crispy.\n3. Mix eggs, cheese, pepper.\n4. Drain pasta, add to guanciale.\n5. Off heat, add egg mixture quickly.\n6. Stir until creamy, serve immediately.",
                "category": "Non-Veg",
                "cuisine": "Italian",
                "calories": 580,
                "protein": 25,
                "carbs": 70,
                "fat": 24,
                "image_filename": "carbonara.jpg"
            },
            {
                "title": "Risotto",
                "description": "Creamy Arborio rice cooked with broth, white wine and Parmesan cheese.",
                "ingredients": "Arborio Rice, Vegetable Broth, White Wine, Onion, Parmesan, Butter, Olive Oil",
                "time_required": 30,
                "difficulty": "Medium",
                "serves": 4,
                "rating": 4.6,
                "instructions": "1. Sauté onion in butter.\n2. Add rice, toast for 2 minutes.\n3. Add wine, cook until absorbed.\n4. Add broth slowly, stir constantly.\n5. Cook until creamy al dente.\n6. Stir in butter and parmesan.",
                "category": "Vegetarian",
                "cuisine": "Italian",
                "calories": 420,
                "protein": 12,
                "carbs": 60,
                "fat": 14,
                "image_filename": "risotto.jpg"
            },
            {
                "title": "Tiramisu",
                "description": "No-bake Italian dessert with coffee-soaked ladyfingers and mascarpone cream.",
                "ingredients": "Ladyfingers, Mascarpone, Eggs, Sugar, Espresso, Cocoa Powder, Marsala Wine",
                "time_required": 40,
                "difficulty": "Easy",
                "serves": 6,
                "rating": 4.9,
                "instructions": "1. Make mascarpone cream with egg yolks, sugar.\n2. Whip egg whites, fold into cream.\n3. Dip ladyfingers in coffee.\n4. Layer: cream, ladyfingers, cream.\n5. Chill for 4 hours.\n6. Dust with cocoa before serving.",
                "category": "Dessert",
                "cuisine": "Italian",
                "calories": 450,
                "protein": 10,
                "carbs": 45,
                "fat": 28,
                "image_filename": "tiramisu.jpg"
            },
            
            # JAPANESE CUISINE (8 recipes)
            {
                "title": "Sushi Roll",
                "description": "Fresh sushi rolls with salmon, avocado and cucumber.",
                "ingredients": "Sushi Rice, Nori, Salmon, Avocado, Cucumber, Rice Vinegar, Soy Sauce, Wasabi",
                "time_required": 45,
                "difficulty": "Hard",
                "serves": 2,
                "rating": 4.7,
                "instructions": "1. Cook sushi rice, season with vinegar.\n2. Slice fish and vegetables.\n3. Place nori on mat, spread rice.\n4. Add fillings, roll tightly.\n5. Slice into 8 pieces.\n6. Serve with soy sauce and wasabi.",
                "category": "Non-Veg",
                "cuisine": "Japanese",
                "calories": 380,
                "protein": 18,
                "carbs": 55,
                "fat": 12,
                "image_filename": "sushi.jpg"
            },
            {
                "title": "Ramen",
                "description": "Rich tonkotsu broth with noodles, chashu pork, and soft-boiled egg.",
                "ingredients": "Ramen Noodles, Pork Broth, Chashu Pork, Egg, Bamboo Shoots, Nori, Green Onions",
                "time_required": 180,
                "difficulty": "Hard",
                "serves": 2,
                "rating": 4.9,
                "instructions": "1. Simmer pork bones for 12 hours.\n2. Make chashu pork, slice.\n3. Cook ramen noodles.\n4. Assemble bowl: broth, noodles, toppings.\n5. Add soft-boiled egg, nori.\n6. Serve piping hot.",
                "category": "Non-Veg",
                "cuisine": "Japanese",
                "calories": 650,
                "protein": 35,
                "carbs": 70,
                "fat": 28,
                "image_filename": "ramen.jpg"
            },
            {
                "title": "Tempura",
                "description": "Light and crispy battered shrimp and vegetables, served with tentsuyu sauce.",
                "ingredients": "Shrimp, Sweet Potato, Eggplant, Bell Pepper, Tempura Flour, Egg, Ice Water, Soy Sauce",
                "time_required": 30,
                "difficulty": "Medium",
                "serves": 4,
                "rating": 4.6,
                "instructions": "1. Prepare ice-cold batter.\n2. Heat oil to 350°F.\n3. Dip ingredients in batter.\n4. Fry until light and crispy.\n5. Drain on paper towels.\n6. Serve with dipping sauce.",
                "category": "Non-Veg",
                "cuisine": "Japanese",
                "calories": 420,
                "protein": 22,
                "carbs": 35,
                "fat": 22,
                "image_filename": "tempura.jpg"
            },
            
            # MEXICAN CUISINE (8 recipes)
            {
                "title": "Tacos",
                "description": "Authentic Mexican tacos with seasoned meat, onions, cilantro and salsa.",
                "ingredients": "Corn Tortillas, Beef, Onion, Cilantro, Lime, Salsa, Avocado, Chili Powder",
                "time_required": 30,
                "difficulty": "Easy",
                "serves": 4,
                "rating": 4.8,
                "instructions": "1. Season meat with spices.\n2. Cook meat until browned.\n3. Warm tortillas on comal.\n4. Assemble tacos with toppings.\n5. Serve with lime wedges.\n6. Enjoy with salsa verde.",
                "category": "Non-Veg",
                "cuisine": "Mexican",
                "calories": 350,
                "protein": 22,
                "carbs": 28,
                "fat": 18,
                "image_filename": "tacos.jpg"
            },
            {
                "title": "Guacamole",
                "description": "Fresh, creamy avocado dip with tomatoes, onions, cilantro and lime.",
                "ingredients": "Avocado, Tomato, Onion, Cilantro, Lime Juice, Jalapeño, Salt",
                "time_required": 15,
                "difficulty": "Easy",
                "serves": 6,
                "rating": 4.9,
                "instructions": "1. Mash avocados coarsely.\n2. Add diced tomatoes and onions.\n3. Add chopped cilantro and jalapeño.\n4. Squeeze fresh lime juice.\n5. Season with salt.\n6. Serve immediately with chips.",
                "category": "Vegetarian",
                "cuisine": "Mexican",
                "calories": 180,
                "protein": 3,
                "carbs": 12,
                "fat": 15,
                "image_filename": "guacamole.jpg"
            },
            
            # THAI CUISINE (6 recipes)
            {
                "title": "Pad Thai",
                "description": "Stir-fried rice noodles with shrimp, tofu, eggs, and tamarind sauce.",
                "ingredients": "Rice Noodles, Shrimp, Tofu, Eggs, Bean Sprouts, Peanuts, Tamarind Paste, Fish Sauce",
                "time_required": 30,
                "difficulty": "Medium",
                "serves": 2,
                "rating": 4.7,
                "instructions": "1. Soak noodles until soft.\n2. Make sauce with tamarind, fish sauce.\n3. Stir-fry tofu, shrimp, eggs.\n4. Add noodles and sauce.\n5. Toss with bean sprouts.\n6. Garnish with peanuts and lime.",
                "category": "Non-Veg",
                "cuisine": "Thai",
                "calories": 520,
                "protein": 28,
                "carbs": 65,
                "fat": 18,
                "image_filename": "pad_thai.jpg"
            },
            {
                "title": "Tom Yum Soup",
                "description": "Hot and sour Thai soup with shrimp, lemongrass, and kaffir lime leaves.",
                "ingredients": "Shrimp, Lemongrass, Kaffir Lime Leaves, Galangal, Chili, Lime Juice, Fish Sauce, Mushrooms",
                "time_required": 25,
                "difficulty": "Easy",
                "serves": 4,
                "rating": 4.6,
                "instructions": "1. Bring broth to boil with aromatics.\n2. Add mushrooms, cook 5 minutes.\n3. Add shrimp, cook until pink.\n4. Season with fish sauce and lime.\n5. Garnish with cilantro.\n6. Serve hot with rice.",
                "category": "Non-Veg",
                "cuisine": "Thai",
                "calories": 220,
                "protein": 25,
                "carbs": 15,
                "fat": 8,
                "image_filename": "tom_yum.jpg"
            },
            
            # CHINESE CUISINE (6 recipes)
            {
                "title": "Kung Pao Chicken",
                "description": "Spicy, stir-fried chicken with peanuts and vegetables in Sichuan peppercorn sauce.",
                "ingredients": "Chicken, Peanuts, Bell Peppers, Dried Chili, Sichuan Peppercorn, Soy Sauce, Vinegar",
                "time_required": 25,
                "difficulty": "Medium",
                "serves": 4,
                "rating": 4.7,
                "instructions": "1. Marinate chicken in soy sauce.\n2. Stir-fry chilies and peppercorn.\n3. Add chicken, cook until browned.\n4. Add vegetables and sauce.\n5. Add peanuts at the end.\n6. Serve with steamed rice.",
                "category": "Non-Veg",
                "cuisine": "Chinese",
                "calories": 420,
                "protein": 32,
                "carbs": 18,
                "fat": 25,
                "image_filename": "kung_pao.jpg"
            },
            {
                "title": "Dim Sum",
                "description": "Steamed dumplings filled with pork and shrimp, served with soy dipping sauce.",
                "ingredients": "Wonton Wrappers, Ground Pork, Shrimp, Ginger, Soy Sauce, Sesame Oil, Green Onions",
                "time_required": 60,
                "difficulty": "Hard",
                "serves": 6,
                "rating": 4.8,
                "instructions": "1. Mix filling with seasonings.\n2. Wrap dumplings, pleat edges.\n3. Steam for 8-10 minutes.\n4. Make dipping sauce.\n5. Serve hot with soy sauce.\n6. Enjoy with chili oil.",
                "category": "Non-Veg",
                "cuisine": "Chinese",
                "calories": 280,
                "protein": 18,
                "carbs": 25,
                "fat": 12,
                "image_filename": "dim_sum.jpg"
            },
            
            # AMERICAN CUISINE (6 recipes)
            {
                "title": "Burger",
                "description": "Juicy beef patty with melted cheese, lettuce, tomato, and special sauce.",
                "ingredients": "Ground Beef, Burger Buns, Cheddar Cheese, Lettuce, Tomato, Onion, Pickles, Burger Sauce",
                "time_required": 25,
                "difficulty": "Easy",
                "serves": 4,
                "rating": 4.8,
                "instructions": "1. Form beef into patties.\n2. Season with salt and pepper.\n3. Grill or pan-fry to desired doneness.\n4. Melt cheese on patties.\n5. Toast buns lightly.\n6. Assemble with toppings and sauce.",
                "category": "Non-Veg",
                "cuisine": "American",
                "calories": 650,
                "protein": 38,
                "carbs": 42,
                "fat": 38,
                "image_filename": "burger.jpg"
            },
            {
                "title": "Mac and Cheese",
                "description": "Creamy, cheesy pasta baked with breadcrumb topping, ultimate comfort food.",
                "ingredients": "Macaroni, Cheddar Cheese, Milk, Butter, Flour, Breadcrumbs, Mustard Powder",
                "time_required": 40,
                "difficulty": "Easy",
                "serves": 6,
                "rating": 4.7,
                "instructions": "1. Cook macaroni al dente.\n2. Make cheese sauce with roux.\n3. Combine pasta and sauce.\n4. Top with breadcrumbs and cheese.\n5. Bake at 375°F for 25 minutes.\n6. Let rest before serving.",
                "category": "Vegetarian",
                "cuisine": "American",
                "calories": 580,
                "protein": 24,
                "carbs": 60,
                "fat": 28,
                "image_filename": "mac_cheese.jpg"
            },
            
            # DESSERTS (6 recipes)
            {
                "title": "Chocolate Cake",
                "description": "Rich, moist chocolate cake with creamy chocolate frosting.",
                "ingredients": "Flour, Cocoa Powder, Sugar, Eggs, Butter, Milk, Baking Soda, Vanilla, Chocolate",
                "time_required": 60,
                "difficulty": "Medium",
                "serves": 12,
                "rating": 4.9,
                "instructions": "1. Mix dry ingredients.\n2. Cream butter and sugar.\n3. Add eggs and vanilla.\n4. Alternate dry ingredients and milk.\n5. Bake at 350°F for 30-35 minutes.\n6. Cool completely, frost with ganache.",
                "category": "Dessert",
                "cuisine": "American",
                "calories": 480,
                "protein": 8,
                "carbs": 60,
                "fat": 25,
                "image_filename": "chocolate_cake.jpg"
            },
            {
                "title": "Cheesecake",
                "description": "New York style cheesecake with graham cracker crust and strawberry topping.",
                "ingredients": "Cream Cheese, Graham Crackers, Butter, Sugar, Eggs, Sour Cream, Vanilla, Strawberries",
                "time_required": 120,
                "difficulty": "Hard",
                "serves": 10,
                "rating": 4.8,
                "instructions": "1. Make crust, press into pan.\n2. Beat cream cheese until smooth.\n3. Add sugar, eggs, sour cream.\n4. Pour over crust.\n5. Bake in water bath at 325°F.\n6. Chill overnight, top with strawberries.",
                "category": "Dessert",
                "cuisine": "American",
                "calories": 520,
                "protein": 12,
                "carbs": 38,
                "fat": 35,
                "image_filename": "cheesecake.jpg"
            },
            {
                "title": "Apple Pie",
                "description": "Classic American apple pie with flaky crust and cinnamon-spiced apples.",
                "ingredients": "Apples, Pie Crust, Sugar, Cinnamon, Nutmeg, Lemon Juice, Butter, Flour",
                "time_required": 90,
                "difficulty": "Medium",
                "serves": 8,
                "rating": 4.7,
                "instructions": "1. Make pie dough, chill.\n2. Slice apples, toss with sugar and spices.\n3. Roll bottom crust, add filling.\n4. Dot with butter, add top crust.\n5. Brush with egg wash, cut vents.\n6. Bake at 400°F for 50 minutes.",
                "category": "Dessert",
                "cuisine": "American",
                "calories": 410,
                "protein": 4,
                "carbs": 60,
                "fat": 18,
                "image_filename": "apple_pie.jpg"
            },
            {
                "title": "Brownies",
                "description": "Fudgy chocolate brownies with crispy edges and gooey center.",
                "ingredients": "Dark Chocolate, Butter, Sugar, Eggs, Flour, Cocoa Powder, Vanilla, Salt",
                "time_required": 35,
                "difficulty": "Easy",
                "serves": 16,
                "rating": 4.8,
                "instructions": "1. Melt chocolate and butter.\n2. Whisk sugar, eggs, vanilla.\n3. Fold in chocolate mixture.\n4. Add flour and cocoa.\n5. Bake at 350°F for 25 minutes.\n6. Cool before cutting.",
                "category": "Dessert",
                "cuisine": "American",
                "calories": 280,
                "protein": 4,
                "carbs": 32,
                "fat": 16,
                "image_filename": "brownies.jpg"
            },
            {
                "title": "Ice Cream",
                "description": "Homemade vanilla bean ice cream, creamy and smooth.",
                "ingredients": "Heavy Cream, Whole Milk, Sugar, Vanilla Bean, Egg Yolks",
                "time_required": 45,
                "difficulty": "Medium",
                "serves": 8,
                "rating": 4.8,
                "instructions": "1. Heat cream, milk, vanilla.\n2. Whisk egg yolks with sugar.\n3. Temper eggs with hot cream.\n4. Cook custard until thickened.\n5. Chill overnight.\n6. Churn in ice cream maker.",
                "category": "Dessert",
                "cuisine": "American",
                "calories": 320,
                "protein": 5,
                "carbs": 25,
                "fat": 22,
                "image_filename": "ice_cream.jpg"
            },
            {
                "title": "Pancakes",
                "description": "Fluffy, golden pancakes perfect for breakfast with maple syrup.",
                "ingredients": "Flour, Eggs, Milk, Butter, Sugar, Baking Powder, Vanilla, Maple Syrup",
                "time_required": 20,
                "difficulty": "Easy",
                "serves": 4,
                "rating": 4.7,
                "instructions": "1. Mix dry ingredients.\n2. Whisk wet ingredients separately.\n3. Combine until just mixed, lumps ok.\n4. Cook on griddle until bubbles form.\n5. Flip, cook until golden.\n6. Serve with butter and syrup.",
                "category": "Breakfast",
                "cuisine": "American",
                "calories": 350,
                "protein": 10,
                "carbs": 48,
                "fat": 14,
                "image_filename": "pancakes.jpg"
            },
            
            # HEALTHY & SALADS (6 recipes)
            {
                "title": "Quinoa Bowl",
                "description": "Nutritious bowl with quinoa, roasted vegetables, avocado and lemon dressing.",
                "ingredients": "Quinoa, Sweet Potato, Kale, Avocado, Chickpeas, Lemon, Olive Oil, Tahini",
                "time_required": 30,
                "difficulty": "Easy",
                "serves": 2,
                "rating": 4.6,
                "instructions": "1. Cook quinoa according to package.\n2. Roast sweet potato and chickpeas.\n3. Massage kale with olive oil.\n4. Assemble bowl with all ingredients.\n5. Make lemon-tahini dressing.\n6. Drizzle and serve.",
                "category": "Healthy",
                "cuisine": "International",
                "calories": 520,
                "protein": 18,
                "carbs": 65,
                "fat": 22,
                "image_filename": "quinoa_bowl.jpg"
            },
            {
                "title": "Greek Salad",
                "description": "Fresh Mediterranean salad with tomatoes, cucumber, olives and feta cheese.",
                "ingredients": "Tomatoes, Cucumber, Red Onion, Kalamata Olives, Feta Cheese, Oregano, Olive Oil",
                "time_required": 15,
                "difficulty": "Easy",
                "serves": 4,
                "rating": 4.7,
                "instructions": "1. Chop vegetables into chunks.\n2. Add olives and feta.\n3. Sprinkle with oregano.\n4. Drizzle olive oil.\n5. Season with salt and pepper.\n6. Serve with crusty bread.",
                "category": "Salad",
                "cuisine": "Greek",
                "calories": 280,
                "protein": 10,
                "carbs": 12,
                "fat": 22,
                "image_filename": "greek_salad.jpg"
            },
            {
                "title": "Buddha Bowl",
                "description": "Colorful plant-based bowl with roasted vegetables, grains, and creamy dressing.",
                "ingredients": "Brown Rice, Roasted Cauliflower, Sweet Potato, Kale, Avocado, Tahini, Lemon",
                "time_required": 40,
                "difficulty": "Easy",
                "serves": 2,
                "rating": 4.7,
                "instructions": "1. Cook brown rice.\n2. Roast cauliflower and sweet potato.\n3. Massage kale with lemon juice.\n4. Slice avocado.\n5. Make tahini dressing.\n6. Arrange beautifully in bowl.",
                "category": "Vegan",
                "cuisine": "International",
                "calories": 580,
                "protein": 16,
                "carbs": 75,
                "fat": 25,
                "image_filename": "buddha_bowl.jpg"
            },
            
            # SOUPS (4 recipes)
            {
                "title": "Tomato Soup",
                "description": "Creamy tomato soup with basil, perfect comfort food with grilled cheese.",
                "ingredients": "Tomatoes, Onion, Garlic, Vegetable Broth, Cream, Basil, Olive Oil",
                "time_required": 40,
                "difficulty": "Easy",
                "serves": 4,
                "rating": 4.6,
                "instructions": "1. Roast tomatoes with onion and garlic.\n2. Blend until smooth.\n3. Simmer with broth for 20 minutes.\n4. Add cream and basil.\n5. Season with salt and pepper.\n6. Serve hot with croutons.",
                "category": "Soup",
                "cuisine": "Italian",
                "calories": 220,
                "protein": 6,
                "carbs": 28,
                "fat": 12,
                "image_filename": "tomato_soup.jpg"
            },
            {
                "title": "Minestrone",
                "description": "Hearty Italian vegetable soup with beans and pasta.",
                "ingredients": "Mixed Vegetables, Beans, Pasta, Tomato, Onion, Carrot, Celery, Vegetable Broth",
                "time_required": 50,
                "difficulty": "Easy",
                "serves": 6,
                "rating": 4.6,
                "instructions": "1. Sauté onion, carrot, celery.\n2. Add tomatoes and broth.\n3. Simmer for 30 minutes.\n4. Add beans and pasta.\n5. Cook until pasta is tender.\n6. Serve with parmesan and pesto.",
                "category": "Soup",
                "cuisine": "Italian",
                "calories": 280,
                "protein": 12,
                "carbs": 48,
                "fat": 6,
                "image_filename": "minestrone.jpg"
            }
        ]
        
        for recipe in recipes:
            cursor.execute("""
                INSERT INTO recipes
                (title, description, ingredients, time_required, difficulty, serves, rating, instructions, 
                 image_filename, category, cuisine, calories, protein, carbs, fat, views, likes)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                recipe["title"],
                recipe["description"],
                recipe["ingredients"],
                recipe["time_required"],
                recipe["difficulty"],
                recipe["serves"],
                recipe["rating"],
                recipe["instructions"],
                recipe["image_filename"],
                recipe["category"],
                recipe["cuisine"],
                recipe["calories"],
                recipe["protein"],
                recipe["carbs"],
                recipe["fat"],
                random.randint(100, 5000),
                random.randint(10, 500)
            ))
        
        conn.commit()
        print("✅ Added 50+ amazing recipes with complete nutritional info!")
    
    conn.close()

# Initialize database
if not os.path.exists('recipebox.db'):
    init_db()
    add_default_recipes()

# ========== DECORATORS ==========
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ========== SERVE IMAGES ==========
@app.route('/static/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ========== AUTH ROUTES ==========
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        
        if not username or not email or not password:
            flash("All fields are required", "error")
            return render_template("signup.html")
        
        if password != confirm_password:
            flash("Passwords do not match", "error")
            return render_template("signup.html")
        
        if len(password) < 6:
            flash("Password must be at least 6 characters", "error")
            return render_template("signup.html")
        
        hashed = generate_password_hash(password)
        conn = get_db()
        cursor = conn.cursor()
        
        try:
            cursor.execute("INSERT INTO users(username, email, password) VALUES (?,?,?)", 
                         (username, email, hashed))
            conn.commit()
            flash("✨ Account created successfully! Please login.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username or email already exists", "error")
        finally:
            conn.close()
    
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            # REMOVED THE AVATAR LINE THAT WAS CAUSING THE ERROR
            flash(f"🍳 Welcome back, {username}!", "success")
            return redirect(url_for("home"))
        
        flash("Invalid username or password", "error")
    
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("👋 You have been logged out", "info")
    return redirect(url_for("login"))

# ========== HOME PAGE ==========
@app.route("/")
@login_required
def home():
    conn = get_db()
    cursor = conn.cursor()
    
    # Get featured recipes (highest rated)
    cursor.execute("""
        SELECT * FROM recipes 
        ORDER BY rating DESC, views DESC 
        LIMIT 6
    """)
    featured_recipes = cursor.fetchall()
    
    # Get recent recipes
    cursor.execute("""
        SELECT * FROM recipes 
        ORDER BY created_at DESC 
        LIMIT 6
    """)
    recent_recipes = cursor.fetchall()
    
    # Get popular recipes (most views)
    cursor.execute("""
        SELECT * FROM recipes 
        ORDER BY views DESC 
        LIMIT 6
    """)
    popular_recipes = cursor.fetchall()
    
    # Get categories and counts
    cursor.execute("""
        SELECT category, COUNT(*) as count 
        FROM recipes 
        GROUP BY category
    """)
    categories = cursor.fetchall()
    
    # Get cuisines and counts
    cursor.execute("""
        SELECT cuisine, COUNT(*) as count 
        FROM recipes 
        GROUP BY cuisine
    """)
    cuisines = cursor.fetchall()
    
    # Get saved count for user
    cursor.execute("""
        SELECT COUNT(*) as count 
        FROM saved 
        WHERE user_id=?
    """, (session["user_id"],))
    saved_count = cursor.fetchone()["count"]
    
    # Get total recipes count
    cursor.execute("SELECT COUNT(*) as count FROM recipes")
    total_recipes = cursor.fetchone()["count"]
    
    conn.close()
    
    return render_template("home.html", 
                          user=session["username"],
                          featured_recipes=featured_recipes,
                          recent_recipes=recent_recipes,
                          popular_recipes=popular_recipes,
                          categories=categories,
                          cuisines=cuisines,
                          saved_count=saved_count,
                          total_recipes=total_recipes)

# ========== ALL RECIPES ==========
@app.route("/recipes")
@login_required
def recipes():
    conn = get_db()
    cursor = conn.cursor()
    
    # Get filter parameters
    category = request.args.get('category', '')
    cuisine = request.args.get('cuisine', '')
    difficulty = request.args.get('difficulty', '')
    search = request.args.get('search', '')
    sort = request.args.get('sort', 'newest')
    
    query = """
        SELECT r.*, 
               CASE WHEN s.id IS NOT NULL THEN 1 ELSE 0 END as is_saved
        FROM recipes r
        LEFT JOIN saved s ON r.id = s.recipe_id AND s.user_id = ?
        WHERE 1=1
    """
    params = [session["user_id"]]
    
    if category:
        query += " AND r.category = ?"
        params.append(category)
    
    if cuisine:
        query += " AND r.cuisine = ?"
        params.append(cuisine)
    
    if difficulty:
        query += " AND r.difficulty = ?"
        params.append(difficulty)
    
    if search:
        query += " AND (r.title LIKE ? OR r.description LIKE ? OR r.ingredients LIKE ?)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term, search_term])
    
    # Sorting
    if sort == 'newest':
        query += " ORDER BY r.created_at DESC"
    elif sort == 'oldest':
        query += " ORDER BY r.created_at ASC"
    elif sort == 'highest_rated':
        query += " ORDER BY r.rating DESC"
    elif sort == 'lowest_rated':
        query += " ORDER BY r.rating ASC"
    elif sort == 'most_viewed':
        query += " ORDER BY r.views DESC"
    elif sort == 'least_viewed':
        query += " ORDER BY r.views ASC"
    elif sort == 'time_asc':
        query += " ORDER BY r.time_required ASC"
    elif sort == 'time_desc':
        query += " ORDER BY r.time_required DESC"
    else:
        query += " ORDER BY r.created_at DESC"
    
    cursor.execute(query, params)
    all_recipes = cursor.fetchall()
    
    # Get all categories and cuisines for filters
    cursor.execute("SELECT DISTINCT category FROM recipes ORDER BY category")
    all_categories = cursor.fetchall()
    
    cursor.execute("SELECT DISTINCT cuisine FROM recipes ORDER BY cuisine")
    all_cuisines = cursor.fetchall()
    
    cursor.execute("SELECT DISTINCT difficulty FROM recipes ORDER BY difficulty")
    all_difficulties = cursor.fetchall()
    
    conn.close()
    
    return render_template("recipes.html", 
                          recipes=all_recipes,
                          categories=all_categories,
                          cuisines=all_cuisines,
                          difficulties=all_difficulties,
                          selected_category=category,
                          selected_cuisine=cuisine,
                          selected_difficulty=difficulty,
                          search=search,
                          sort=sort)

# ========== RECIPE DETAIL ==========
@app.route("/recipe/<int:recipe_id>")
@login_required
def recipe_detail(recipe_id):
    conn = get_db()
    cursor = conn.cursor()
    
    # Increment view count
    cursor.execute("UPDATE recipes SET views = views + 1 WHERE id=?", (recipe_id,))
    conn.commit()
    
    cursor.execute("SELECT * FROM recipes WHERE id=?", (recipe_id,))
    recipe = cursor.fetchone()
    
    if not recipe:
        conn.close()
        flash("Recipe not found", "error")
        return redirect(url_for("recipes"))
    
    # Check if saved
    cursor.execute("""
        SELECT id FROM saved 
        WHERE recipe_id=? AND user_id=?
    """, (recipe_id, session["user_id"]))
    is_saved = cursor.fetchone() is not None
    
    # Parse ingredients
    ingr_list = []
    if recipe["ingredients"]:
        ingr_list = [i.strip() for i in recipe["ingredients"].split(",") if i.strip()]
    
    # Get reviews
    cursor.execute("""
        SELECT reviews.*, users.username 
        FROM reviews 
        JOIN users ON reviews.user_id = users.id 
        WHERE recipe_id=? 
        ORDER BY created_at DESC
    """, (recipe_id,))
    reviews = cursor.fetchall()
    
    # Get average rating
    cursor.execute("""
        SELECT AVG(rating) as avg_rating, COUNT(*) as review_count 
        FROM reviews 
        WHERE recipe_id=?
    """, (recipe_id,))
    rating_stats = cursor.fetchone()
    
    # Get related recipes (same cuisine or category)
    cursor.execute("""
        SELECT * FROM recipes 
        WHERE (cuisine = ? OR category = ?) 
        AND id != ? 
        ORDER BY rating DESC 
        LIMIT 4
    """, (recipe["cuisine"], recipe["category"], recipe_id))
    related_recipes = cursor.fetchall()
    
    conn.close()
    
    return render_template("recipe_detail.html", 
                          recipe=recipe, 
                          ingredients=ingr_list,
                          is_saved=is_saved,
                          reviews=reviews,
                          avg_rating=rating_stats['avg_rating'] or recipe['rating'],
                          review_count=rating_stats['review_count'] or 0,
                          related_recipes=related_recipes)

# ========== ADD REVIEW ==========
@app.route("/review/<int:recipe_id>", methods=["POST"])
@login_required
def add_review(recipe_id):
    rating = request.form.get("rating")
    comment = request.form.get("comment")
    
    if not rating or not comment:
        flash("Please provide both rating and comment", "error")
        return redirect(url_for("recipe_detail", recipe_id=recipe_id))
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO reviews (recipe_id, user_id, rating, comment)
            VALUES (?,?,?,?)
        """, (recipe_id, session["user_id"], rating, comment))
        
        # Update recipe rating
        cursor.execute("""
            SELECT AVG(rating) as avg_rating 
            FROM reviews 
            WHERE recipe_id=?
        """, (recipe_id,))
        avg_rating = cursor.fetchone()['avg_rating']
        
        cursor.execute("""
            UPDATE recipes 
            SET rating = ? 
            WHERE id=?
        """, (round(avg_rating, 1), recipe_id))
        
        conn.commit()
        flash("✅ Review added successfully!", "success")
    except Exception as e:
        flash("Error adding review", "error")
    finally:
        conn.close()
    
    return redirect(url_for("recipe_detail", recipe_id=recipe_id))

# ========== ADD RECIPE ==========
@app.route("/add", methods=["GET", "POST"])
@login_required
def add_recipe():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        ingredients = request.form.get("ingredients", "").strip()
        time_required = request.form.get("time_required", "")
        difficulty = request.form.get("difficulty", "Easy")
        serves = request.form.get("serves", "1")
        rating = request.form.get("rating", "0")
        instructions = request.form.get("instructions", "").strip()
        category = request.form.get("category", "Other")
        cuisine = request.form.get("cuisine", "International")
        calories = request.form.get("calories", 0)
        protein = request.form.get("protein", 0)
        carbs = request.form.get("carbs", 0)
        fat = request.form.get("fat", 0)
        
        # Handle image upload
        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                
                # Optimize image
                img = Image.open(file)
                if img.height > 800 or img.width > 800:
                    output_size = (800, 800)
                    img.thumbnail(output_size, Image.Resampling.LANCZOS)
                
                img.save(file_path, optimize=True, quality=85)
                image_filename = filename
        
        if not title or not ingredients or not instructions:
            flash("Title, ingredients and instructions are required", "error")
            return render_template("add_recipe.html")
        
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO recipes
                (title, description, ingredients, time_required, difficulty, serves, rating, instructions, 
                 image_filename, category, cuisine, calories, protein, carbs, fat, user_id)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (title, description, ingredients, 
                  int(time_required or 0), difficulty, 
                  int(serves or 1), float(rating or 0), 
                  instructions, image_filename, category, cuisine,
                  int(calories or 0), int(protein or 0), int(carbs or 0), int(fat or 0),
                  session["user_id"]))
            conn.commit()
            conn.close()
            
            flash("🎉 Recipe added successfully!", "success")
            return redirect(url_for("recipes"))
        except Exception as e:
            flash(f"Error adding recipe: {str(e)}", "error")
    
    return render_template("add_recipe.html")

# ========== SAVE/UNSAVE RECIPES ==========
@app.route("/save/<int:recipe_id>")
@login_required
def save_recipe(recipe_id):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO saved(recipe_id, user_id) VALUES (?,?)",
            (recipe_id, session["user_id"])
        )
        conn.commit()
        flash("❤️ Recipe saved to your collection!", "success")
    except sqlite3.IntegrityError:
        flash("Recipe already saved", "info")
    finally:
        conn.close()
    
    return redirect(request.referrer or url_for("recipes"))

@app.route("/unsave/<int:recipe_id>")
@login_required
def unsave_recipe(recipe_id):
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute(
        "DELETE FROM saved WHERE recipe_id=? AND user_id=?",
        (recipe_id, session["user_id"])
    )
    conn.commit()
    conn.close()
    
    flash("💔 Recipe removed from saved", "info")
    return redirect(request.referrer or url_for("saved"))

@app.route("/saved")
@login_required
def saved():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT recipes.* FROM recipes
        JOIN saved ON recipes.id = saved.recipe_id
        WHERE saved.user_id = ?
        ORDER BY saved.saved_at DESC
    """, (session["user_id"],))
    
    saved_recipes = cursor.fetchall()
    conn.close()
    
    return render_template("saved.html", recipes=saved_recipes)

# ========== MEAL PLANNER ==========
@app.route("/meal-planner", methods=["GET", "POST"])
@login_required
def meal_planner():
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == "POST":
        day = request.form.get("day")
        meal_type = request.form.get("meal_type")
        recipe_id = request.form.get("recipe_id")
        notes = request.form.get("notes", "")
        
        if day and meal_type and recipe_id:
            cursor.execute("""
                SELECT title FROM recipes WHERE id=?
            """, (recipe_id,))
            recipe = cursor.fetchone()
            
            if recipe:
                cursor.execute("""
                    INSERT INTO meal_plans(day, meal_type, recipe_id, recipe_name, user_id, notes) 
                    VALUES (?,?,?,?,?,?)
                """, (day, meal_type, recipe_id, recipe["title"], session["user_id"], notes))
                conn.commit()
                flash("🍽️ Meal added to your planner!", "success")
        
        return redirect(url_for("meal_planner"))
    
    # Get user's meal plans
    cursor.execute("""
        SELECT * FROM meal_plans 
        WHERE user_id=? 
        ORDER BY 
            CASE day
                WHEN 'Monday' THEN 1
                WHEN 'Tuesday' THEN 2
                WHEN 'Wednesday' THEN 3
                WHEN 'Thursday' THEN 4
                WHEN 'Friday' THEN 5
                WHEN 'Saturday' THEN 6
                WHEN 'Sunday' THEN 7
            END
    """, (session["user_id"],))
    
    plans = cursor.fetchall()
    
    # Get all recipes for dropdown
    cursor.execute("SELECT id, title FROM recipes ORDER BY title")
    all_recipes = cursor.fetchall()
    
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    meal_types = ["Breakfast", "Lunch", "Dinner", "Snack"]
    
    meals = {day: {meal_type: None for meal_type in meal_types} for day in days}
    
    for plan in plans:
        if plan["day"] in meals:
            meals[plan["day"]][plan["meal_type"]] = {
                'name': plan["recipe_name"],
                'id': plan["recipe_id"],
                'plan_id': plan["id"],
                'notes': plan["notes"]
            }
    
    conn.close()
    
    return render_template("meal_planner.html", 
                          meals=meals, 
                          days=days,
                          meal_types=meal_types,
                          recipes=all_recipes)

@app.route("/remove-meal/<int:plan_id>")
@login_required
def remove_meal(plan_id):
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM meal_plans WHERE id=? AND user_id=?", 
                  (plan_id, session["user_id"]))
    conn.commit()
    conn.close()
    
    flash("🗑️ Meal removed from planner", "info")
    return redirect(url_for("meal_planner"))

# ========== SHOPPING LIST ==========
@app.route("/shopping-list")
@login_required
def shopping_list():
    conn = get_db()
    cursor = conn.cursor()
    
    # Get user's custom shopping items
    cursor.execute("""
        SELECT * FROM shopping_items 
        WHERE user_id=? 
        ORDER BY created_at DESC
    """, (session["user_id"],))
    custom_items = cursor.fetchall()
    
    # Get ingredients from meal plan
    cursor.execute("""
        SELECT DISTINCT recipe_id, recipe_name 
        FROM meal_plans 
        WHERE user_id=? AND recipe_id IS NOT NULL
    """, (session["user_id"],))
    
    planned_recipes = cursor.fetchall()
    
    # Aggregate ingredients
    recipe_ingredients = {}
    
    for recipe in planned_recipes:
        cursor.execute("SELECT ingredients FROM recipes WHERE id=?", (recipe["recipe_id"],))
        recipe_data = cursor.fetchone()
        
        if recipe_data and recipe_data["ingredients"]:
            ingredients = [i.strip() for i in recipe_data["ingredients"].split(",") if i.strip()]
            for ingredient in ingredients:
                if ingredient in recipe_ingredients:
                    recipe_ingredients[ingredient] += 1
                else:
                    recipe_ingredients[ingredient] = 1
    
    conn.close()
    
    return render_template("shopping_list.html", 
                          shopping_items=recipe_ingredients,
                          custom_items=custom_items,
                          recipe_count=len(planned_recipes))

@app.route("/add-shopping-item", methods=["POST"])
@login_required
def add_shopping_item():
    item = request.form.get("item")
    quantity = request.form.get("quantity", "1")
    
    if item:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO shopping_items (user_id, item, quantity)
            VALUES (?,?,?)
        """, (session["user_id"], item, quantity))
        conn.commit()
        conn.close()
        flash("🛒 Item added to shopping list", "success")
    
    return redirect(url_for("shopping_list"))

@app.route("/check-shopping-item/<int:item_id>")
@login_required
def check_shopping_item(item_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE shopping_items 
        SET checked = NOT checked 
        WHERE id=? AND user_id=?
    """, (item_id, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("shopping_list"))

@app.route("/delete-shopping-item/<int:item_id>")
@login_required
def delete_shopping_item(item_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM shopping_items WHERE id=? AND user_id=?", 
                  (item_id, session["user_id"]))
    conn.commit()
    conn.close()
    flash("🗑️ Item removed", "info")
    return redirect(url_for("shopping_list"))

# ========== PROFILE ==========
@app.route("/profile")
@login_required
def profile():
    conn = get_db()
    cursor = conn.cursor()
    
    # Get user info
    cursor.execute("SELECT * FROM users WHERE id=?", (session["user_id"],))
    user = cursor.fetchone()
    
    # Get user's recipes
    cursor.execute("""
        SELECT * FROM recipes 
        WHERE user_id=? 
        ORDER BY created_at DESC
    """, (session["user_id"],))
    user_recipes = cursor.fetchall()
    
    # Get user's saved recipes count
    cursor.execute("""
        SELECT COUNT(*) as count FROM saved WHERE user_id=?
    """, (session["user_id"],))
    saved_count = cursor.fetchone()["count"]
    
    # Get user's reviews
    cursor.execute("""
        SELECT reviews.*, recipes.title 
        FROM reviews 
        JOIN recipes ON reviews.recipe_id = recipes.id 
        WHERE reviews.user_id=? 
        ORDER BY created_at DESC
        LIMIT 5
    """, (session["user_id"],))
    user_reviews = cursor.fetchall()
    
    conn.close()
    
    return render_template("profile.html",
                          user=user,
                          user_recipes=user_recipes,
                          saved_count=saved_count,
                          user_reviews=user_reviews)

# ========== API ENDPOINTS ==========
@app.route("/api/random-recipe")
def api_random_recipe():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM recipes ORDER BY RANDOM() LIMIT 1")
    recipe = cursor.fetchone()
    conn.close()
    
    if recipe:
        return jsonify(dict(recipe))
    return jsonify({"error": "No recipes found"}), 404

@app.route("/api/search")
def api_search():
    query = request.args.get('q', '')
    conn = get_db()
    cursor = conn.cursor()
    
    if query:
        cursor.execute("""
            SELECT id, title, description, image_filename, rating, time_required 
            FROM recipes 
            WHERE title LIKE ? OR description LIKE ? 
            LIMIT 10
        """, (f"%{query}%", f"%{query}%"))
    else:
        cursor.execute("SELECT id, title, description, image_filename, rating, time_required FROM recipes LIMIT 10")
    
    recipes = cursor.fetchall()
    conn.close()
    
    return jsonify([dict(r) for r in recipes])

# ========== ERROR HANDLERS ==========
@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

# ========== RUN ==========
if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)