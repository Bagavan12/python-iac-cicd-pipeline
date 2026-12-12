"""Minimal restaurant menu application for an IaC coursework project."""

# Import Flask, JSON response support and HTML template rendering.
from flask import Flask, jsonify, render_template

# Initialize the Flask application.
app = Flask(__name__)

# Group menu items by category; prices are in Malaysian ringgit (RM).
MENU = [
    {"category": "Main Course", "items": [
        {"name": "Nasi Lemak", "description": "Coconut rice, sambal, egg and anchovies", "price": 8.50},
        {"name": "Chicken Rice", "description": "Steamed chicken with fragrant rice", "price": 9.00},
        {"name": "Fried Noodles", "description": "Stir-fried noodles with vegetables", "price": 7.50},
    ]},
    {"category": "Drinks", "items": [
        {"name": "Teh Tarik", "description": "Malaysian pulled milk tea", "price": 3.50},
        {"name": "Iced Lemon Tea", "description": "Refreshing lemon tea", "price": 4.00},
    ]},
    {"category": "Desserts", "items": [
        {"name": "Cendol", "description": "Shaved ice with coconut milk and palm sugar", "price": 5.50},
        {"name": "Ice Cream", "description": "Two scoops of vanilla ice cream", "price": 4.50},
    ]},
]


@app.get("/")
def home():
    """Render the restaurant menu using the Jinja2 HTML template."""
    return render_template("index.html", menu=MENU)


@app.get("/health")
def health():
    """Return HTTP 200 and JSON status for IaC health checks."""
    return jsonify(status="ok"), 200


# Start the development server only when this file is executed directly.
# Bind to localhost on port 5000 with debug mode disabled.
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
