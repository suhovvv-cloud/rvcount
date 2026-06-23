from flask import Flask, render_template, request, redirect, url_for, session, g
import sqlite3
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'super_secret_key_marketplace_2025'

DATABASE = 'database.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                city TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                old_price REAL,
                description TEXT,
                image_url TEXT,
                category TEXT,
                rating REAL DEFAULT 4.5,
                reviews INTEGER DEFAULT 0,
                in_stock INTEGER DEFAULT 1
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cart (
                user_id INTEGER,
                product_id INTEGER,
                quantity INTEGER DEFAULT 1
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                total REAL,
                status TEXT,
                items TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Добавляем товары с картинками Open Placeholder
        cursor.execute("SELECT COUNT(*) FROM products")
        if cursor.fetchone()[0] == 0:
            products = [
                ("iPhone 15 Pro 128GB", 89990, 99990, "Титановый корпус, динамический остров, USB-C, 48MP камера", "https://openplaceholder.com/400x400/iPhone%2015%20Pro", "Электроника", 4.9, 156),
                ("AirPods Pro 2", 24990, 29990, "Активное шумоподавление, пространственное аудио", "https://openplaceholder.com/400x400/AirPods%20Pro%202", "Электроника", 4.8, 89),
                ("MacBook Pro 14 M3", 159990, 179990, "Чип M3 Pro, 18GB RAM, 512GB SSD", "https://openplaceholder.com/400x400/MacBook%20Pro", "Электроника", 5.0, 43),
                ("Samsung Galaxy S24 Ultra", 79990, 89990, "200MP камера, S Pen, AI функции", "https://openplaceholder.com/400x400/Galaxy%20S24%20Ultra", "Электроника", 4.7, 112),
                ("Sony WH-1000XM5", 34990, 39990, "Лучшее шумоподавление, 30 часов работы", "https://openplaceholder.com/400x400/Sony%20WH-1000XM5", "Электроника", 4.9, 203),
                ("iPad Pro 11 M2", 79990, 89990, "120Hz дисплей, чип M2, поддержка Apple Pencil", "https://openplaceholder.com/400x400/iPad%20Pro%20M2", "Электроника", 4.8, 67),
                ("Черная футболка", 1990, 3990, "Хлопок 100%, классический крой", "https://openplaceholder.com/400x400/Black%20T-Shirt", "Одежда", 4.5, 89),
                ("Джинсы skinny", 3990, 6990, "Синие джинсы, эластан", "https://openplaceholder.com/400x400/Skinny%20Jeans", "Одежда", 4.6, 45),
                ("Свитшот оверсайз", 3490, 5990, "Теплый, с капюшоном", "https://openplaceholder.com/400x400/Oversize%20Hoodie", "Одежда", 4.7, 112),
                ("Кеды белые", 5990, 8990, "Натуральная кожа", "https://openplaceholder.com/400x400/White%20Sneakers", "Обувь", 4.8, 203),
                ("Apple Watch S9", 45990, 49990, "Всегда активный дисплей, датчик температуры", "https://openplaceholder.com/400x400/Apple%20Watch%20S9", "Электроника", 4.8, 78),
                ("Игровая мышь Logitech", 5990, 8990, "RGB подсветка, 16000 DPI", "https://openplaceholder.com/400x400/Logitech%20Mouse", "Электроника", 4.6, 34),
            ]
            for p in products:
                cursor.execute('''INSERT INTO products 
                    (name, price, old_price, description, image_url, category, rating, reviews, in_stock)
                    VALUES (?,?,?,?,?,?,?,?,1)''', p)
        
        # Создаём тестового пользователя
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO users (username, password, email, city) VALUES (?, ?, ?, ?)",
                          ("demo", "demo123", "demo@test.com", "Москва"))
        
        db.commit()

init_db()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ============ ГЛАВНАЯ ============
@app.route('/')
def index():
    db = get_db()
    products = db.execute("SELECT * FROM products WHERE in_stock = 1 ORDER BY id DESC LIMIT 12").fetchall()
    cart_count = 0
    if 'user_id' in session:
        cart_count = db.execute("SELECT SUM(quantity) as total FROM cart WHERE user_id = ?", (session['user_id'],)).fetchone()['total'] or 0
    return render_template('index.html', products=products, cart_count=cart_count)

# ============ ПОИСК ============
@app.route('/search')
def search():
    db = get_db()
    query = request.args.get('q', '')
    category = request.args.get('category', '')
    
    sql = "SELECT * FROM products WHERE in_stock = 1"
    params = []
    
    if query:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f'%{query}%', f'%{query}%'])
    if category:
        sql += " AND category = ?"
        params.append(category)
    
    sql += " ORDER BY id DESC"
    products = db.execute(sql, params).fetchall()
    
    cart_count = 0
    if 'user_id' in session:
        cart_count = db.execute("SELECT SUM(quantity) as total FROM cart WHERE user_id = ?", (session['user_id'],)).fetchone()['total'] or 0
    
    return render_template('search.html', products=products, query=query, cart_count=cart_count)

# ============ КАТЕГОРИЯ ============
@app.route('/category/<category>')
def category_page(category):
    db = get_db()
    products = db.execute("SELECT * FROM products WHERE category = ? AND in_stock = 1", (category,)).fetchall()
    cart_count = 0
    if 'user_id' in session:
        cart_count = db.execute("SELECT SUM(quantity) as total FROM cart WHERE user_id = ?", (session['user_id'],)).fetchone()['total'] or 0
    return render_template('category.html', products=products, category=category, cart_count=cart_count)

# ============ КАРТОЧКА ТОВАРА ============
@app.route('/product/<int:product_id>')
def product_detail(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    similar = db.execute("SELECT * FROM products WHERE category = ? AND id != ? AND in_stock = 1 LIMIT 4", (product['category'], product_id)).fetchall()
    cart_count = 0
    if 'user_id' in session:
        cart_count = db.execute("SELECT SUM(quantity) as total FROM cart WHERE user_id = ?", (session['user_id'],)).fetchone()['total'] or 0
    return render_template('product.html', product=product, similar=similar, cart_count=cart_count)

# ============ КОРЗИНА ============
@app.route('/cart')
@login_required
def cart():
    db = get_db()
    cart_items = db.execute('''
        SELECT c.*, p.name, p.price, p.image_url 
        FROM cart c 
        JOIN products p ON c.product_id = p.id 
        WHERE c.user_id = ?
    ''', (session['user_id'],)).fetchall()
    
    total = sum(item['price'] * item['quantity'] for item in cart_items)
    cart_count = sum(item['quantity'] for item in cart_items)
    
    return render_template('cart.html', cart_items=cart_items, total=total, cart_count=cart_count)

@app.route('/add_to_cart', methods=['POST'])
@login_required
def add_to_cart():
    product_id = request.form['product_id']
    db = get_db()
    
    existing = db.execute("SELECT * FROM cart WHERE user_id = ? AND product_id = ?", 
                          (session['user_id'], product_id)).fetchone()
    
    if existing:
        db.execute("UPDATE cart SET quantity = quantity + 1 WHERE user_id = ? AND product_id = ?",
                   (session['user_id'], product_id))
    else:
        db.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, 1)",
                   (session['user_id'], product_id))
    db.commit()
    return redirect(url_for('cart'))

@app.route('/update_cart', methods=['POST'])
@login_required
def update_cart():
    product_id = request.form['product_id']
    quantity = int(request.form['quantity'])
    db = get_db()
    
    if quantity <= 0:
        db.execute("DELETE FROM cart WHERE user_id = ? AND product_id = ?", (session['user_id'], product_id))
    else:
        db.execute("UPDATE cart SET quantity = ? WHERE user_id = ? AND product_id = ?",
                   (quantity, session['user_id'], product_id))
    db.commit()
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    db = get_db()
    cart_items = db.execute('''
        SELECT c.*, p.name, p.price 
        FROM cart c 
        JOIN products p ON c.product_id = p.id 
        WHERE c.user_id = ?
    ''', (session['user_id'],)).fetchall()
    
    if not cart_items:
        return redirect(url_for('cart'))
    
    total = sum(item['price'] * item['quantity'] for item in cart_items)
    items_str = ", ".join([f"{item['name']} x{item['quantity']}" for item in cart_items])
    
    db.execute("INSERT INTO orders (user_id, total, status, items) VALUES (?, ?, ?, ?)",
               (session['user_id'], total, "Оплачен", items_str))
    db.execute("DELETE FROM cart WHERE user_id = ?", (session['user_id'],))
    db.commit()
    return redirect(url_for('orders'))

# ============ ЗАКАЗЫ ============
@app.route('/orders')
@login_required
def orders():
    db = get_db()
    orders_list = db.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC", (session['user_id'],)).fetchall()
    cart_count = db.execute("SELECT SUM(quantity) as total FROM cart WHERE user_id = ?", (session['user_id'],)).fetchone()['total'] or 0
    return render_template('orders.html', orders=orders_list, cart_count=cart_count)

# ============ ПРОФИЛЬ ============
@app.route('/profile')
@login_required
def profile():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    cart_count = db.execute("SELECT SUM(quantity) as total FROM cart WHERE user_id = ?", (session['user_id'],)).fetchone()['total'] or 0
    return render_template('profile.html', user=user, cart_count=cart_count)

@app.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    email = request.form['email']
    phone = request.form['phone']
    city = request.form['city']
    db = get_db()
    db.execute("UPDATE users SET email = ?, phone = ?, city = ? WHERE id = ?", 
               (email, phone, city, session['user_id']))
    db.commit()
    return redirect(url_for('profile'))

# ============ АВТОРИЗАЦИЯ ============
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password)).fetchone()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error="Неверное имя пользователя или пароль")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        db = get_db()
        try:
            db.execute("INSERT INTO users (username, password, email, city) VALUES (?, ?, ?, ?)", 
                      (username, password, email, ""))
            db.commit()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            return render_template('register.html', error="Пользователь с таким именем уже существует")
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)