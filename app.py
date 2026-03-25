"""
Online Do'kon — Flask Web Application (Ultra Enhanced)
Security: CSRF, rate limiting, input sanitization, secure headers
"""
import os
import re
import time
import secrets
import sqlite3
import hashlib
from functools import wraps
from collections import defaultdict
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, abort, g, make_response
)
import csv
import json
# import requests (unused)
from io import StringIO
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from markupsafe import escape
from translations import TRANSLATIONS

# --- App Config ---
app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

DB_PATH = os.path.join(app.root_path, 'database.db')

# --- Rate Limiting ---
rate_limit_store = defaultdict(list)

def check_rate_limit(key, max_requests=10, window=60):
    now = time.time()
    rate_limit_store[key] = [t for t in rate_limit_store[key] if now - t < window]
    if len(rate_limit_store[key]) >= max_requests:
        return False
    rate_limit_store[key].append(now)
    return True

# --- CSRF Protection ---
def generate_csrf_token():
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

def validate_csrf():
    token = session.get('_csrf_token')
    form_token = request.form.get('_csrf_token') or request.headers.get('X-CSRF-Token')
    if not token or token != form_token:
        abort(403)

app.jinja_env.globals['csrf_token'] = generate_csrf_token

# --- Security Headers ---
@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response

# --- Database Helper ---
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT

def sanitize_input(text):
    if text is None:
        return ''
    return str(escape(text.strip()))

def validate_phone(phone):
    clean = re.sub(r'[\s\-\(\)\+]', '', phone)
    return len(clean) >= 9 and clean.isdigit()

def luhn_check(card_number):
    digits = [int(d) for d in card_number.replace(' ', '') if d.isdigit()]
    if len(digits) != 16:
        return False
    checksum = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0

# --- Admin Auth ---
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

# --- Context Processor ---
@app.context_processor
def inject_globals():
    cart = session.get('cart', {})
    count = sum(item['quantity'] for item in cart.values())
    
    # Default language set to Russian if not specified
    lang = request.cookies.get('lang', 'ru')
    if lang not in ['uz', 'ru']:
        lang = 'ru'
    
    def t(key):
        # Fallback to Russian translations
        return TRANSLATIONS.get(lang, TRANSLATIONS['ru']).get(key, key)
    
    return dict(cart_count=count, lang=lang, t=t)

@app.route('/set_lang/<lang>')
def set_lang(lang):
    if lang not in ['uz', 'ru']:
        lang = 'ru'
    resp = redirect(request.referrer or url_for('index'))
    resp.set_cookie('lang', lang, max_age=60*60*24*365)
    return resp

@app.template_filter('format_price')
def format_price(value):
    try:
        return "{:,}".format(int(value)).replace(",", " ")
    except (ValueError, TypeError):
        return value

# ============================================================
#                      USER ROUTES
# ============================================================

@app.route('/')
def index():
    db = get_db()
    
    # Auto-delete products older than 3 months
    try:
        db.execute("DELETE FROM products WHERE created_at < datetime('now', '-3 months')")
        db.commit()
    except Exception:
        pass
        
    search = request.args.get('search', '').strip()
    category_id = request.args.get('category', '', type=str)
    page = request.args.get('page', 1, type=int)
    per_page = 20

    query = "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id"
    count_query = "SELECT COUNT(*) FROM products p"
    params = []
    conditions = []

    if search:
        conditions.append("p.name LIKE ?")
        params.append(f'%{search}%')
    if category_id:
        conditions.append("p.category_id = ?")
        params.append(category_id)

    if conditions:
        where = " WHERE " + " AND ".join(conditions)
        query += where
        count_query += where

    total = db.execute(count_query, params).fetchone()[0]
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))

    query += " ORDER BY p.id DESC LIMIT ? OFFSET ?"
    params.extend([per_page, (page - 1) * per_page])

    products = db.execute(query, params).fetchall()
    categories = db.execute("SELECT * FROM categories ORDER BY id").fetchall()
    db.close()

    return render_template('index.html', products=products, categories=categories,
                           search=search, selected_category=category_id,
                           page=page, total_pages=total_pages, total=total)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    db = get_db()
    product = db.execute(
        "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.id = ?",
        (product_id,)
    ).fetchone()
    if not product:
        db.close()
        abort(404)
    related = db.execute(
        "SELECT * FROM products WHERE category_id = ? AND id != ? ORDER BY RANDOM() LIMIT 4",
        (product['category_id'], product_id)
    ).fetchall()
    db.close()
    return render_template('product.html', product=product, related=related)

# --- Cart ---
@app.route('/cart')
def cart():
    cart_data = session.get('cart', {})
    items = []
    total = 0
    discount_percent = session.get('discount_percent', 0)
    
    if cart_data:
        db = get_db()
        for pid, info in cart_data.items():
            product = db.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if product:
                subtotal = product['price'] * info['quantity']
                total += subtotal
                items.append({'product': product, 'quantity': info['quantity'], 'subtotal': subtotal})
        db.close()
    
    discount_amount = (total * discount_percent) / 100
    grand_total = total - discount_amount
    
    return render_template('cart.html', items=items, total=total, 
                           discount_percent=discount_percent, 
                           discount_amount=discount_amount,
                           grand_total=grand_total)

@app.route('/cart/apply-promo', methods=['POST'])
def cart_apply_promo():
    if not request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        validate_csrf()
    
    code = request.form.get('promo_code', '').strip().upper()
    if not code:
        return jsonify({'success': False, 'message': "Kod kiriting!"})
    
    db = get_db()
    promo = db.execute("SELECT * FROM promo_codes WHERE code = ? AND is_active = 1", (code,)).fetchone()
    db.close()
    
    if promo:
        session['discount_percent'] = promo['discount_percent']
        session['applied_promo'] = code
        return jsonify({
            'success': True, 
            'message': f"Tabriklaymiz! {promo['discount_percent']}% chegirma qo'llanildi.",
            'discount_percent': promo['discount_percent']
        })
    else:
        return jsonify({'success': False, 'message': "Noto'g'ri yoki faol emas kod!"})

@app.route('/cart/add', methods=['POST'])
def cart_add():
    if not request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        validate_csrf()
    
    product_id = str(request.form.get('product_id'))
    quantity = int(request.form.get('quantity', 1))

    db = get_db()
    product = db.execute("SELECT stock FROM products WHERE id = ?", (product_id,)).fetchone()
    db.close()

    if not product or product['stock'] < 1:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': "Mahsulot omborda qolmagan!"})
        flash("Mahsulot omborda qolmagan!", 'error')
        return redirect(request.referrer or url_for('index'))

    cart = session.get('cart', {})
    current_qty = cart.get(product_id, {}).get('quantity', 0)
    if current_qty + quantity > product['stock']:
        quantity = product['stock'] - current_qty

    if product_id in cart:
        cart[product_id]['quantity'] += quantity
    else:
        cart[product_id] = {'quantity': quantity}
    session['cart'] = cart

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        count = sum(item['quantity'] for item in cart.values())
        return jsonify({'success': True, 'cart_count': count})

    flash("Savatchaga qo'shildi!", 'success')
    return redirect(request.referrer or url_for('index'))

@app.route('/cart/update', methods=['POST'])
def cart_update():
    if not request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        validate_csrf()
    
    product_id = str(request.form.get('product_id'))
    quantity = int(request.form.get('quantity', 1))

    cart = session.get('cart', {})
    if product_id in cart:
        if quantity <= 0:
            del cart[product_id]
        else:
            db = get_db()
            product = db.execute("SELECT stock FROM products WHERE id = ?", (product_id,)).fetchone()
            db.close()
            if product and quantity > product['stock']:
                quantity = product['stock']
            cart[product_id]['quantity'] = quantity
    session['cart'] = cart
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True})
    return redirect(url_for('cart'))

@app.route('/cart/remove', methods=['POST'])
def cart_remove():
    if not request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        validate_csrf()
    
    product_id = str(request.form.get('product_id'))
    cart = session.get('cart', {})
    if product_id in cart:
        del cart[product_id]
    session['cart'] = cart
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True})
    return redirect(url_for('cart'))

@app.route('/checkout')
def checkout():
    cart_data = session.get('cart', {})
    if not cart_data:
        flash("Savatchangiz bo'sh!", 'warning')
        return redirect(url_for('cart'))
    
    items = []
    total = 0
    discount_percent = session.get('discount_percent', 0)
    
    db = get_db()
    for pid, info in cart_data.items():
        product = db.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
        if product:
            subtotal = product['price'] * info['quantity']
            total += subtotal
            items.append({'product': product, 'quantity': info['quantity'], 'subtotal': subtotal})
    db.close()
    
    discount_amount = (total * discount_percent) / 100
    grand_total = total - discount_amount
    
    return render_template('checkout.html', items=items, total=total,
                           discount_percent=discount_percent,
                           discount_amount=discount_amount,
                           grand_total=grand_total)

@app.route('/checkout', methods=['POST'])
def checkout_post():
    validate_csrf()
    
    ip = request.remote_addr
    if not check_rate_limit(f'checkout_{ip}', max_requests=5, window=60):
        flash("Juda ko'p so'rov! 1 daqiqa kuting.", 'error')
        return redirect(url_for('checkout'))

    cart_data = session.get('cart', {})
    if not cart_data:
        return redirect(url_for('cart'))

    name = sanitize_input(request.form.get('customer_name', ''))
    phone = request.form.get('phone', '').strip()
    address = sanitize_input(request.form.get('address', ''))
    # Simplified: no payment method needed; will redirect to Telegram after order creation
    payment_method = ''  # placeholder

    
    if not all([name, phone, address]):
        flash("Barcha maydonlarni to'ldiring!", 'error')
        return redirect(url_for('checkout'))

    if not validate_phone(phone):
        flash("Telefon raqamni to'g'ri kiriting!", 'error')
        return redirect(url_for('checkout'))

    masked_card = "N/A (Telegram)"

    db = get_db()
    total = 0
    order_items = []

    for pid, info in cart_data.items():
        product = db.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
        if product:
            if product['stock'] < info['quantity']:
                flash(f"'{product['name']}' omborda faqat {product['stock']} ta qolgan!", 'error')
                db.close()
                return redirect(url_for('cart'))
            subtotal = product['price'] * info['quantity']
            total += subtotal
            order_items.append((pid, info['quantity'], product['price']))

    cursor = db.execute(
        "INSERT INTO orders (customer_name, phone, address, total_price, payment_method, card_number) VALUES (?, ?, ?, ?, ?, ?)",
        (name, phone, address, total, payment_method, masked_card)
    )
    order_id = cursor.lastrowid

    for pid, qty, price in order_items:
        db.execute("INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                   (order_id, pid, qty, price))
        db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (qty, pid))

    db.commit()
    
    db.close()
    # Clear cart
    session.pop('cart', None)
    session.pop('discount_percent', None)
    session.pop('applied_promo', None)

    return redirect('https://t.me/Noutbuk_Notebook_Notbuk_laptop/38808?single')

@app.route('/order/success/<int:order_id>')
def order_success(order_id):
    # After order creation, directly send user to Telegram channel
    return redirect('https://t.me/Noutbuk_Notebook_Notbuk_laptop/38808?single')

@app.route('/order/<int:order_id>')
def order_status(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    items = []
    if order:
        items = db.execute(
            """SELECT oi.*, p.name, p.image, p.image_url FROM order_items oi
               JOIN products p ON oi.product_id = p.id
               WHERE oi.order_id = ?""", (order_id,)
        ).fetchall()
    db.close()
    if not order:
        abort(404)
    return render_template('order_status.html', order=order, items=items)

# ============================================================
#                      ADMIN ROUTES
# ============================================================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        validate_csrf()
        ip = request.remote_addr
        if not check_rate_limit(f'login_{ip}', max_requests=5, window=60):
            flash("Juda ko'p urinish! 1 daqiqa kuting.", 'error')
            return render_template('admin/login.html')

        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        db.close()
        if user and check_password_hash(user['password'], password):
            session['admin_logged_in'] = True
            session['admin_username'] = username
            session.permanent = True
            return redirect(url_for('admin_dashboard'))
        flash("Login yoki parol noto'g'ri!", 'error')
    return render_template('admin/login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    return redirect(url_for('admin_login'))

@app.route('/admin')
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    db = get_db()
    product_count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    order_count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    new_orders = db.execute("SELECT COUNT(*) FROM orders WHERE status = 'Qabul qilindi'").fetchone()[0]
    total_revenue = db.execute("SELECT COALESCE(SUM(total_price), 0) FROM orders WHERE status = 'Yakunlandi'").fetchone()[0]
    low_stock_count = db.execute("SELECT COUNT(*) FROM products WHERE stock <= 5").fetchone()[0]
    categories_count = db.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    
    # Advanced Stats
    today = time.strftime('%Y-%m-%d')
    revenue_today = db.execute("SELECT COALESCE(SUM(total_price), 0) FROM orders WHERE DATE(created_at) = ?", (today,)).fetchone()[0]
    
    recent_orders = db.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 5").fetchall()
    low_stock_products = db.execute(
        "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.stock <= 5 ORDER BY p.stock ASC"
    ).fetchall()
    payment_stats = db.execute(
        "SELECT payment_method, COUNT(*) as cnt, COALESCE(SUM(total_price), 0) as total FROM orders GROUP BY payment_method"
    ).fetchall()
    db.close()
    
    return render_template('admin/dashboard.html',
                           product_count=product_count, order_count=order_count,
                           new_orders=new_orders, total_revenue=total_revenue,
                           revenue_today=revenue_today,
                           low_stock_count=low_stock_count, categories_count=categories_count,
                           recent_orders=recent_orders, payment_stats=payment_stats,
                           low_stock_products=low_stock_products)


# --- Admin Products ---
@app.route('/admin/products')
@admin_required
def admin_products():
    db = get_db()
    products = db.execute(
        "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id ORDER BY p.id DESC"
    ).fetchall()
    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    db.close()
    return render_template('admin/products.html', products=products, categories=categories)

@app.route('/admin/products/add', methods=['GET', 'POST'])
@admin_required
def admin_product_add():
    db = get_db()
    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()

    if request.method == 'POST':
        validate_csrf()
        name = sanitize_input(request.form.get('name', ''))
        price = request.form.get('price', 0, type=float)
        description = sanitize_input(request.form.get('description', ''))
        category_id = request.form.get('category_id', type=int)
        stock = request.form.get('stock', 0, type=int)
        image_url = request.form.get('image_url', '').strip()
        image_filename = None

        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            image_filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        if name and price > 0:
            db.execute(
                "INSERT INTO products (name, price, description, image, category_id, stock, image_url) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (name, price, description, image_filename, category_id, stock, image_url or None)
            )
            db.commit()
            flash("Mahsulot qo'shildi!", 'success')
            db.close()
            return redirect(url_for('admin_products'))
        flash("Nom va narxni to'g'ri kiriting!", 'error')

    db.close()
    return render_template('admin/product_form.html', product=None, categories=categories)

@app.route('/admin/products/edit/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def admin_product_edit(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()

    if not product:
        db.close()
        abort(404)

    if request.method == 'POST':
        validate_csrf()
        name = sanitize_input(request.form.get('name', ''))
        price = request.form.get('price', 0, type=float)
        description = sanitize_input(request.form.get('description', ''))
        category_id = request.form.get('category_id', type=int)
        stock = request.form.get('stock', 0, type=int)
        image_url = request.form.get('image_url', '').strip()
        image_filename = product['image']

        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            image_filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        if name and price > 0:
            db.execute(
                "UPDATE products SET name=?, price=?, description=?, image=?, category_id=?, stock=?, image_url=? WHERE id=?",
                (name, price, description, image_filename, category_id, stock, image_url or None, product_id)
            )
            db.commit()
            flash("Mahsulot yangilandi!", 'success')
            db.close()
            return redirect(url_for('admin_products'))
        flash("Nom va narxni to'g'ri kiriting!", 'error')

    db.close()
    return render_template('admin/product_form.html', product=product, categories=categories)

@app.route('/admin/products/delete/<int:product_id>', methods=['POST'])
@admin_required
def admin_product_delete(product_id):
    validate_csrf()
    db = get_db()
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    db.close()
    flash("Mahsulot o'chirildi!", 'success')
    return redirect(url_for('admin_products'))

# --- Admin Orders ---
@app.route('/admin/orders')
@admin_required
def admin_orders():
    db = get_db()
    orders = db.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
    db.close()
    return render_template('admin/orders.html', orders=orders)


@app.route('/admin/orders/export-excel')
@admin_required
def admin_export_excel():
    """
    Admin uchun buyurtmalarni Excelga oson ochiladigan formatda eksport qilish.
    (Bu yerda `.csv` generatsiya qilinadi, `vnd.ms-excel` MIME bilan Excel oson ochadi.)
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT id, customer_name, phone, address, total_price, payment_method, status, created_at
        FROM orders
        ORDER BY created_at DESC
        """
    ).fetchall()
    db.close()

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'order_id',
        'customer_name',
        'phone',
        'address',
        'total_price',
        'payment_method',
        'status',
        'created_at'
    ])

    for o in rows:
        writer.writerow([
            o['id'],
            o['customer_name'],
            o['phone'],
            o['address'],
            o['total_price'],
            o['payment_method'],
            o['status'],
            o['created_at']
        ])

    resp = make_response(output.getvalue())
    resp.headers['Content-Disposition'] = 'attachment; filename=orders.csv'
    resp.headers['Content-Type'] = 'application/vnd.ms-excel'
    return resp


@app.route('/admin/categories')
@admin_required
def admin_categories():
    db = get_db()
    categories = db.execute("SELECT * FROM categories ORDER BY id ASC").fetchall()
    db.close()
    return render_template('admin/categories.html', categories=categories)

@app.route('/admin/categories/add', methods=['POST'])
@admin_required
def admin_category_add():
    validate_csrf()
    name = sanitize_input(request.form.get('name', ''))
    if name:
        db = get_db()
        db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        db.commit()
        db.close()
        flash("Kategoriya qo'shildi!", 'success')
    return redirect(url_for('admin_categories'))

@app.route('/admin/categories/delete/<int:category_id>', methods=['POST'])
@admin_required
def admin_category_delete(category_id):
    validate_csrf()
    db = get_db()
    # Check if category is used
    used = db.execute("SELECT COUNT(*) FROM products WHERE category_id = ?", (category_id,)).fetchone()[0]
    if used > 0:
        db.close()
        flash("Kategoriyada mahsulotlar bor! Avval ularni o'chiring yoki kategoriyasini o'zgartiring.", 'error')
    else:
        db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        db.commit()
        db.close()
        flash("Kategoriya o'chirildi!", 'success')
    return redirect(url_for('admin_categories'))

@app.route('/admin/orders/status/<int:order_id>', methods=['POST'])
@admin_required
def admin_order_status(order_id):
    validate_csrf()
    new_status = request.form.get('status', 'Qabul qilindi')
    db = get_db()
    db.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    db.commit()
    db.close()
    flash("Buyurtma holati yangilandi!", 'success')
    return redirect(url_for('admin_orders'))



# --- OTP Verification System ---
otp_store = {}  # phone -> {code, expires, attempts}

@app.route('/api/send-otp', methods=['POST'])
def send_otp():
    data = request.get_json()
    phone = data.get('phone', '').strip()
    
    clean_phone = re.sub(r'[\s\-\(\)\+]', '', phone)
    if len(clean_phone) < 9 or not clean_phone.isdigit():
        return jsonify({'success': False, 'message': "Telefon raqamni to'g'ri kiriting!"})
    
    ip = request.remote_addr
    if not check_rate_limit(f'otp_{ip}', max_requests=5, window=120):
        return jsonify({'success': False, 'message': "Juda ko'p so'rov! 2 daqiqa kuting."})
    
    code = str(secrets.randbelow(900000) + 100000)
    otp_store[clean_phone] = {
        'code': code,
        'expires': time.time() + 120,
        'attempts': 0
    }
    session['otp_phone'] = clean_phone
    
    # In production, integrate SMS API (Eskiz, PlayMobile, etc.)
    # For demo, we'll flash the code for testing
    print(f"[OTP] Telefon: {phone}, Kod: {code}")
    
    masked_phone = phone[:8] + '** **' + phone[-2:] if len(phone) > 4 else phone
    return jsonify({
        'success': True, 
        'message': f"Tasdiqlash kodi {masked_phone} raqamiga yuborildi",
        'demo_code': code  # Remove in production
    })

@app.route('/api/verify-otp', methods=['POST'])
def verify_otp():
    data = request.get_json()
    code = data.get('code', '').strip()
    phone = session.get('otp_phone', '')
    
    if not phone or phone not in otp_store:
        return jsonify({'success': False, 'message': "Avval kodni so'rang!"})
    
    otp_data = otp_store[phone]
    
    if otp_data['attempts'] >= 5:
        del otp_store[phone]
        return jsonify({'success': False, 'message': "Juda ko'p urinish! Qayta kod oling."})
    
    if time.time() > otp_data['expires']:
        del otp_store[phone]
        return jsonify({'success': False, 'message': "Kod muddati tugagan! Qayta kod oling."})
    
    otp_data['attempts'] += 1
    
    if code == otp_data['code']:
        session['otp_verified'] = True
        session['otp_verified_at'] = time.time()
        del otp_store[phone]
        return jsonify({'success': True, 'message': "Tasdiqlandi! ✅"})
    
    remaining = 5 - otp_data['attempts']
    return jsonify({'success': False, 'message': f"Kod noto'g'ri! {remaining} ta urinish qoldi."})


# --- Error Handlers ---
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(403)
def forbidden(e):
    flash("Ruxsat berilmadi!", 'error')
    return redirect(url_for('index'))


# --- Run ---
if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)
