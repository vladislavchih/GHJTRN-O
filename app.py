from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, jsonify
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from werkzeug.utils import secure_filename
app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'static/uploads/avatars'
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            password TEXT NOT NULL,
            reg_ip TEXT NOT NULL,
            last_login_ip TEXT,
            last_login_time TEXT,
            registration_time TEXT DEFAULT CURRENT_TIMESTAMP,
            is_admin INTEGER DEFAULT 0,
            avatar TEXT,
            full_name TEXT,
            orders_count INTEGER DEFAULT 0,
            orders_total REAL DEFAULT 0,
            gender TEXT DEFAULT 'male',
            theme TEXT DEFAULT 'purple'
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            image_url TEXT,
            category TEXT,
            is_new INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            popularity INTEGER DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1,
            total_price REAL NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    cursor.execute('SELECT * FROM users WHERE name = ?', ('admin',))
    if not cursor.fetchone():
        hashed_password = generate_password_hash('admin123')
        cursor.execute('''
            INSERT INTO users (name, password, reg_ip, is_admin, full_name)
            VALUES (?, ?, ?, ?, ?)
        ''', ('admin', hashed_password, '127.0.0.1', 1, 'Администратор Системы'))
    
    cursor.execute('SELECT COUNT(*) FROM products')
    if cursor.fetchone()[0] == 0:
        sample_products = [
            ('Смартфон Premium', 'Мощный смартфон с AMOLED-экраном', 89999.99, '/static/images/phone.jpg', 'electronics', 1, 150),
            ('Ноутбук Ultra', 'Легкий и производительный ноутбук', 189999.99, '/static/images/laptop.jpg', 'electronics', 1, 120),
            ('Наушники Pro', 'Беспроводные наушники с шумоподавлением', 28999.99, '/static/images/headphones.jpg', 'electronics', 1, 200),
            ('Футболка Classic', 'Хлопковая футболка премиального качества', 4999.99, '/static/images/tshirt.jpg', 'clothing', 0, 80),
            ('Джинсы Modern', 'Стильные джинсы современного кроя', 8999.99, '/static/images/jeans.jpg', 'clothing', 0, 95),
            ('Кроссовки Sport', 'Удобные кроссовки для активного образа жизни', 12999.99, '/static/images/sneakers.jpg', 'clothing', 0, 110),
            ('Кофеварка Deluxe', 'Автоматическая кофеварка для настоящих ценителей', 34999.99, '/static/images/coffeemaker.jpg', 'home', 1, 75),
            ('Чайник Elegance', 'Стеклянный чайник с подсветкой', 7999.99, '/static/images/kettle.jpg', 'home', 0, 60),
            ('Плед Comfort', 'Мягкий и теплый плед для уютных вечеров', 4499.99, '/static/images/blanket.jpg', 'home', 0, 50)
        ]
        
        for product in sample_products:
            cursor.execute('''
                INSERT INTO products (name, description, price, image_url, category, is_new, popularity)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', product)
    
    conn.commit()
    conn.close()

init_db()

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_client_ip():
    """Получаем реальный IP клиента, даже за прокси"""
    if request.headers.getlist("X-Forwarded-For"):
        return request.headers.getlist("X-Forwarded-For")[0].split(',')[0].strip()
    return request.remote_addr

def is_logged_in():
    """Проверяем, вошел ли пользователь"""
    return 'user_id' in session

def is_admin():
    """Проверяем, является ли пользователь администратором"""
    if not is_logged_in():
        return False
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT is_admin FROM users WHERE id = ?', (session['user_id'],))
    result = cursor.fetchone()
    conn.close()
    
    return result and result[0] == 1

def get_user_theme():
    """Получаем тему пользователя"""
    if not is_logged_in():
        return 'purple'
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT theme FROM users WHERE id = ?', (session['user_id'],))
    result = cursor.fetchone()
    conn.close()
    
    return result[0] if result else 'purple'

@app.route('/')
def home():
    if is_logged_in():
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM products WHERE is_new = 1 LIMIT 3')
        new_products = cursor.fetchall()
        
        cursor.execute('SELECT * FROM products ORDER BY popularity DESC LIMIT 3')
        popular_products = cursor.fetchall()
        
        cursor.execute('SELECT COUNT(*) FROM cart WHERE user_id = ?', (session['user_id'],))
        cart_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM favorites WHERE user_id = ?', (session['user_id'],))
        favorites_count = cursor.fetchone()[0]
        
        conn.close()
        
        session['cart_count'] = cart_count
        session['favorites_count'] = favorites_count
        
        return render_template('index.html', 
                             new_products=new_products, 
                             popular_products=popular_products,
                             theme=get_user_theme())
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if is_logged_in():
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        password = request.form.get('password')
        ip_address = get_client_ip()
        
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE name = ?', (name,))
        user = cursor.fetchone()
        
        if user and check_password_hash(user[3], password):
            cursor.execute('''
                UPDATE users 
                SET last_login_ip = ?, last_login_time = ?
                WHERE id = ?
            ''', (ip_address, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user[0]))
            conn.commit()
            conn.close()
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            session['is_admin'] = bool(user[8])
            session['theme'] = user[13] if user[13] else 'purple'
            
            return redirect(url_for('home'))
        else:
            conn.close()
            flash("Неверное имя пользователя или пароль", "error")
            return redirect(url_for('login'))
    
    return render_template('login.html', theme='purple')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if is_logged_in():
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        age = request.form.get('age')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        full_name = request.form.get('full_name')
        gender = request.form.get('gender', 'male')
        ip_address = get_client_ip()
        
        if not name or not password or not confirm_password:
            flash("Необходимо заполнить все обязательные поля", "error")
            return redirect(url_for('register'))
        
        if password != confirm_password:
            flash("Пароли не совпадают", "error")
            return redirect(url_for('register'))
        
        if len(password) < 6:
            flash("Пароль должен содержать не менее 6 символов", "error")
            return redirect(url_for('register'))
        
        hashed_password = generate_password_hash(password)
        
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        try:

            default_avatar = '/static/images/male-avatar.png' if gender == 'male' else '/static/images/female-avatar.png'
            
            cursor.execute('''
                INSERT INTO users (name, age, password, reg_ip, last_login_ip, last_login_time, full_name, gender, avatar)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, age, hashed_password, ip_address, ip_address, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), full_name, gender, default_avatar))
            conn.commit()
            
          
            user_id = cursor.lastrowid
            
            conn.close()
            
            
            session['user_id'] = user_id
            session['user_name'] = name
            session['is_admin'] = False
            session['theme'] = 'purple'
            
            return redirect(url_for('profile'))
        except sqlite3.IntegrityError:
            conn.close()
            flash("Пользователь с таким именем уже существует", "error")
            return redirect(url_for('register'))
    
    return render_template('register.html', theme='purple')

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    if request.method == 'POST':

        if 'avatar' in request.files:
            file = request.files['avatar']
            if file and allowed_file(file.filename):
                filename = secure_filename(f"{session['user_id']}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                
    
                cursor.execute('UPDATE users SET avatar = ? WHERE id = ?', 
                              (f'/static/uploads/avatars/{filename}', session['user_id']))
                conn.commit()
                flash("Аватар успешно обновлен", "success")
        
        
        full_name = request.form.get('full_name')
        age = request.form.get('age')
        gender = request.form.get('gender')
        theme = request.form.get('theme')
        
        if full_name:
            cursor.execute('UPDATE users SET full_name = ? WHERE id = ?', 
                          (full_name, session['user_id']))
            conn.commit()
        
        if age:
            cursor.execute('UPDATE users SET age = ? WHERE id = ?', 
                          (age, session['user_id']))
            conn.commit()
            
        if gender:
            cursor.execute('UPDATE users SET gender = ? WHERE id = ?', 
                          (gender, session['user_id']))
            conn.commit()
            
        if theme:
            cursor.execute('UPDATE users SET theme = ? WHERE id = ?', 
                          (theme, session['user_id']))
            conn.commit()
            session['theme'] = theme
            
        flash("Профиль успешно обновлен", "success")
   
    cursor.execute('''
        SELECT name, age, reg_ip, last_login_ip, last_login_time, registration_time, 
               avatar, full_name, orders_count, orders_total, gender, theme
        FROM users WHERE id = ?
    ''', (session['user_id'],))
    user = cursor.fetchone()
    conn.close()
    
    return render_template('profile.html', 
                         name=user[0],
                         age=user[1],
                         last_login=user[4],
                         reg_time=user[5],
                         avatar=user[6] if user[6] else ('/static/images/male-avatar.png' if user[10] == 'male' else '/static/images/female-avatar.png'),
                         full_name=user[7],
                         orders_count=user[8],
                         orders_total=user[9],
                         gender=user[10],
                         theme=user[11],
                         user_theme=get_user_theme())

@app.route('/catalog')
def catalog():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    category = request.args.get('category', 'all')
    sort_by = request.args.get('sort_by', 'popularity')
    min_price = request.args.get('min_price', 0)
    max_price = request.args.get('max_price', 10000)
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
 
    query = 'SELECT * FROM products WHERE price BETWEEN ? AND ?'
    params = [min_price, max_price]
    
    if category != 'all':
        query += ' AND category = ?'
        params.append(category)
    
    if sort_by == 'price_asc':
        query += ' ORDER BY price ASC'
    elif sort_by == 'price_desc':
        query += ' ORDER BY price DESC'
    elif sort_by == 'popularity':
        query += ' ORDER BY popularity DESC'
    elif sort_by == 'newest':
        query += ' ORDER BY created_at DESC'
    else:
        query += ' ORDER BY popularity DESC'
    
    cursor.execute(query, params)
    products = cursor.fetchall()
    

    cursor.execute('SELECT COUNT(*) FROM cart WHERE user_id = ?', (session['user_id'],))
    cart_count = cursor.fetchone()[0]
    
    
    cursor.execute('SELECT COUNT(*) FROM favorites WHERE user_id = ?', (session['user_id'],))
    favorites_count = cursor.fetchone()[0]
    
    conn.close()
    
    session['cart_count'] = cart_count
    session['favorites_count'] = favorites_count
  
    product_rows = [products[i:i+3] for i in range(0, len(products), 3)]
    
    return render_template('catalog.html', 
                         product_rows=product_rows, 
                         category=category,
                         sort_by=sort_by,
                         min_price=min_price,
                         max_price=max_price,
                         theme=get_user_theme())

@app.route('/order/<int:product_id>', methods=['POST'])
def order_product(product_id):
    if not is_logged_in():
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    

    cursor.execute('SELECT * FROM products WHERE id = ?', (product_id,))
    product = cursor.fetchone()
    
    if product:
    
        cursor.execute('''
            INSERT INTO orders (user_id, product_id, total_price)
            VALUES (?, ?, ?)
        ''', (session['user_id'], product_id, product[3]))

        cursor.execute('''
            UPDATE users 
            SET orders_count = orders_count + 1, 
                orders_total = orders_total + ?
            WHERE id = ?
        ''', (product[3], session['user_id']))
        
        cursor.execute('''
            UPDATE products 
            SET popularity = popularity + 1 
            WHERE id = ?
        ''', (product_id,))
        
        conn.commit()
    
    conn.close()
    
    return redirect(url_for('order_success'))

@app.route('/order/success')
def order_success():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    return render_template('order_success.html', theme=get_user_theme())

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    if not is_logged_in():
        return jsonify({'success': False, 'message': 'Необходимо авторизоваться'})
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM cart WHERE user_id = ? AND product_id = ?', (session['user_id'], product_id))
    existing_item = cursor.fetchone()
    
    if existing_item:
    
        cursor.execute('UPDATE cart SET quantity = quantity + 1 WHERE id = ?', (existing_item[0],))
    else:

        cursor.execute('INSERT INTO cart (user_id, product_id) VALUES (?, ?)', (session['user_id'], product_id))
    
    conn.commit()
    

    cursor.execute('SELECT COUNT(*) FROM cart WHERE user_id = ?', (session['user_id'],))
    cart_count = cursor.fetchone()[0]
    
    conn.close()
    
    session['cart_count'] = cart_count
    
    return jsonify({'success': True, 'cart_count': cart_count})

@app.route('/remove_from_cart/<int:cart_id>', methods=['POST'])
def remove_from_cart(cart_id):
    if not is_logged_in():
        return jsonify({'success': False, 'message': 'Необходимо авторизоваться'})
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM cart WHERE id = ? AND user_id = ?', (cart_id, session['user_id']))
    conn.commit()

    cursor.execute('SELECT COUNT(*) FROM cart WHERE user_id = ?', (session['user_id'],))
    cart_count = cursor.fetchone()[0]
    
    conn.close()
    
    session['cart_count'] = cart_count
    
    return jsonify({'success': True, 'cart_count': cart_count})

@app.route('/cart')
def view_cart():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''
        SELECT c.id, p.id, p.name, p.price, p.image_url, c.quantity 
        FROM cart c 
        JOIN products p ON c.product_id = p.id 
        WHERE c.user_id = ?
    ''', (session['user_id'],))
    cart_items = cursor.fetchall()
    

    total = sum(item[3] * item[5] for item in cart_items)
    
    conn.close()
    
    return render_template('cart.html', cart_items=cart_items, total=total, theme=get_user_theme())

@app.route('/add_to_favorites/<int:product_id>', methods=['POST'])
def add_to_favorites(product_id):
    if not is_logged_in():
        return jsonify({'success': False, 'message': 'Необходимо авторизоваться'})
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM favorites WHERE user_id = ? AND product_id = ?', (session['user_id'], product_id))
    existing_item = cursor.fetchone()
    
    if not existing_item:

        cursor.execute('INSERT INTO favorites (user_id, product_id) VALUES (?, ?)', (session['user_id'], product_id))
        conn.commit()

    cursor.execute('SELECT COUNT(*) FROM favorites WHERE user_id = ?', (session['user_id'],))
    favorites_count = cursor.fetchone()[0]
    
    conn.close()
    
    session['favorites_count'] = favorites_count
    
    return jsonify({'success': True, 'favorites_count': favorites_count})

@app.route('/remove_from_favorites/<int:favorite_id>', methods=['POST'])
def remove_from_favorites(favorite_id):
    if not is_logged_in():
        return jsonify({'success': False, 'message': 'Необходимо авторизоваться'})
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    

    cursor.execute('DELETE FROM favorites WHERE id = ? AND user_id = ?', (favorite_id, session['user_id']))
    conn.commit()
    
 
    cursor.execute('SELECT COUNT(*) FROM favorites WHERE user_id = ?', (session['user_id'],))
    favorites_count = cursor.fetchone()[0]
    
    conn.close()
    
    session['favorites_count'] = favorites_count
    
    return jsonify({'success': True, 'favorites_count': favorites_count})

@app.route('/favorites')
def view_favorites():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
 
    cursor.execute('''
        SELECT f.id, p.id, p.name, p.price, p.image_url, p.description 
        FROM favorites f 
        JOIN products p ON f.product_id = p.id 
        WHERE f.user_id = ?
    ''', (session['user_id'],))
    favorite_items = cursor.fetchall()
    
    conn.close()
    

    product_rows = [favorite_items[i:i+3] for i in range(0, len(favorite_items), 3)]
    
    return render_template('favorites.html', product_rows=product_rows, theme=get_user_theme())

@app.route('/admin/users')
def admin_users():
    if not is_logged_in() or not is_admin():
        return "Доступ запрещен", 403
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, name, age, reg_ip, last_login_ip, last_login_time, registration_time 
        FROM users
    ''')
    users = cursor.fetchall()
    conn.close()
    
    return render_template('admin_users.html', users=users, theme=get_user_theme())

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':

    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    
    app.run(debug=True)
