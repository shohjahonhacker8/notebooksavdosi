"""
Database initialization — 500 products with real Unsplash images.
Enhanced schema: image_url for external images, CSRF, security.
"""
import sqlite3
import os
import random
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database.db')

# Unsplash image URLs by category
IMAGES = {
    1: [  # Noutbuklar
        "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=400&h=400&fit=crop",
        "https://images.unsplash.com/photo-1525547719571-a2d4ac8945e2?w=400&h=400&fit=crop",
        "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=400&h=400&fit=crop",
    ],
    2: [  # Kompyuter qismlari
        "https://images.unsplash.com/photo-1591488320449-011701bb6704?w=400&h=400&fit=crop",
        "https://images.unsplash.com/photo-1587202372775-e229f172b9d7?w=400&h=400&fit=crop",
        "https://images.unsplash.com/photo-1555617766-c94804975da3?w=400&h=400&fit=crop",
    ],
    3: [  # Aksessuarlar
        "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop",
        "https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=400&h=400&fit=crop",
        "https://images.unsplash.com/photo-1606220945770-b5b6c2c55bf1?w=400&h=400&fit=crop",
    ],
}

# Product templates per category
PRODUCT_TEMPLATES = {
    1: [  # Noutbuklar
        ("Lenovo IdeaPad {v}", 4500000, 7000000, "15.6\" FHD, Intel i{v2}, {r}GB RAM, {s}GB SSD."),
        ("HP Pavilion {v}", 6000000, 9000000, "FHD IPS, Intel i{v2}, {r}GB RAM, 512GB SSD."),
        ("Acer Aspire {v}", 4000000, 6500000, "AMD Ryzen {v2}, {r}GB RAM, {s}GB SSD."),
        ("MacBook Air M{v}", 14000000, 20000000, "Liquid Retina, M{v} chip, {r}GB RAM. Ultra yengil."),
        ("Dell Inspiron {v}", 5500000, 8000000, "15.6\" FHD, Intel i{v2}, {r}GB RAM, {s}GB SSD."),
    ],
    2: [  # Kompyuter qismlari
        ("Videokarta RTX {v}0", 4000000, 15000000, "NVIDIA GeForce RTX {v}0, {r}GB GDDR6X, Ray Tracing."),
        ("Protsessor Intel Core i{v2}", 1500000, 8000000, "12th Gen Intel Core i{v2}, LGA 1700, 5.0GHz Turbo."),
        ("Operativ xotira DDR{v2} {r}GB", 300000, 1500000, "DDR{v2} RAM, {r}GB to'plam, RGB yoritish."),
    ],
    3: [  # Aksessuarlar
        ("Simsiz quloqchin TWS-{v}", 200000, 1500000, "Hi-Res Audio, shovqinni bekor qilish (ANC)."),
        ("USB-C Hub {v}-in-1 Pro", 150000, 600000, "4K HDMI, USB 3.0, SD Reader."),
        ("Power Bank {s}000mAh PD", 200000, 800000, "{s}000mAh, 65W tez quvvatlash."),
    ],
}

def generate_products():
    """Generate 150 products programmatically (50 per category)"""
    products = []
    suffixes = ['', ' Plus', ' Max', ' Lite', ' Pro', ' Neo']
    for cat_id in [1, 2, 3]:
        templates = PRODUCT_TEMPLATES[cat_id]
        images = IMAGES[cat_id]
        count = 0
        pass_num = 0
        while count < 30: # Reduced to 30 each for speed
            for i, tmpl in enumerate(templates):
                if count >= 30:
                    break
                name_tmpl, min_price, max_price, desc_tmpl = tmpl
                v = i + 1 + (pass_num * 10)
                v2 = random.choice([3, 5, 7])
                r = random.choice([8, 16, 32])
                s = random.choice([256, 512, 1024])
                name = name_tmpl.format(v=v, v2=v2, r=r, s=s)
                if pass_num > 0:
                    name += suffixes[pass_num % len(suffixes)]
                desc = desc_tmpl.format(v=v, v2=v2, r=r, s=s)
                price = random.randint(min_price // 1000, max_price // 1000) * 1000
                stock = random.randint(5, 50)
                image_url = images[random.randint(0, len(images)-1)]
                products.append((name, price, desc, None, cat_id, stock, image_url))
                count += 1
            pass_num += 1
    return products


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # --- Create Tables ---
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        icon TEXT DEFAULT ''
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        description TEXT,
        image TEXT,
        category_id INTEGER,
        stock INTEGER DEFAULT 0,
        image_url TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES categories(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_name TEXT NOT NULL,
        phone TEXT NOT NULL,
        address TEXT NOT NULL,
        total_price REAL NOT NULL,
        status TEXT DEFAULT 'Qabul qilindi',
        payment_method TEXT DEFAULT 'Naqd pul',
        card_number TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS promo_codes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        discount_percent INTEGER NOT NULL,
        is_active INTEGER DEFAULT 1
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS wishlist (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        product_id INTEGER NOT NULL,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )''')

    c.execute("SELECT COUNT(*) FROM promo_codes")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO promo_codes (code, discount_percent) VALUES (?, ?)", ('WELCOME10', 10))
        c.execute("INSERT INTO promo_codes (code, discount_percent) VALUES (?, ?)", ('TECH20', 20))

    # --- Seed Admin ---
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        hashed_pw = generate_password_hash('notebooksavdosi_abdurauf')
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", ('notebooksavdosi', hashed_pw))

    # --- Seed Categories ---
    categories = [
        ('Noutbuklar', '1F4BB'), ('Kompyuter qismlari', '1F5A5'), ('Aksessuarlar', '1F3A7')
    ]
    c.execute("SELECT COUNT(*) FROM categories")
    if c.fetchone()[0] == 0:
        for cat_name, cat_icon in categories:
            c.execute("INSERT INTO categories (name, icon) VALUES (?, ?)", (cat_name, cat_icon))

    # --- Seed Products ---
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        products = generate_products()
        for p in products:
            c.execute("INSERT INTO products (name, price, description, image, category_id, stock, image_url) VALUES (?, ?, ?, ?, ?, ?, ?)", p)

    conn.commit()
    conn.close()
    print("[OK] Database tayyor!")


if __name__ == '__main__':
    init_db()
