#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import html
import json
import asyncio
import logging
import random
import string
import io
import re
import time
import threading
import imaplib
import email
import sqlite3
import uuid
import sys
from datetime import datetime, timedelta
import requests
import qrcode
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes
)
from telegram.request import HTTPXRequest

# ============================================
# ✅ CONFIG
# ============================================

TOKEN = os.getenv("TOKEN", "9050207744:AAHcU1IgaSV3rx_9Azh02GzV9e0tEIrcVZo").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "8221931283"))

GMAIL_USER = os.getenv("GMAIL_USER", "").strip()
APP_PASSWORD = os.getenv("APP_PASSWORD", "").strip()
RECEIVER_UPI = os.getenv("RECEIVER_UPI", "vikrambhaiyaaa@fam").strip()
MIN_AMOUNT = float(os.getenv("MIN_AMOUNT", "1"))
if MIN_AMOUNT.is_integer():
    MIN_AMOUNT = int(MIN_AMOUNT)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_db_env = os.getenv("DB_FILE", "store_data.db").strip() or "store_data.db"
DB_FILE = _db_env if os.path.isabs(_db_env) else os.path.join(BASE_DIR, _db_env)
_db_dir = os.path.dirname(DB_FILE)
if _db_dir:
    os.makedirs(_db_dir, exist_ok=True)
REFERRAL_COMMISSION_PERCENT = float(os.getenv("REFERRAL_COMMISSION_PERCENT", "0.5"))  # referrer ko referred user ke har deposit ka 0.5% milega
WELCOME_BANNER = os.getenv("WELCOME_BANNER", "").strip()

# ============================================
# 🎯 PREMIUM EMOJI IDs - ONLY FOR BUTTONS
# ============================================

BUTTON_EMOJIS = {
    "shop": "6334784630809435068",
    "profile": "6215104357789081549",
    "add_balance": "",
    "order_history": "6147464060305676048",
    "deposit_history": "",
    "referral": "",
    "tutorial": "6237742262822901946",
    "support": "6147460667281511517",
    "download": "6235475653961979149",
    "back": "",
    "confirm": "",
    "cancel": "6237755976653477546",
    "clear": "6237704110628413424",
    "android_nonroot": "",
    "android_root": "",
    "pc": "",
    "ios": "",
    "star": "6129769198773083022",
    "plan": "",
    "warning": "6242147417504879292",
    "broadcast": "6147460667281511517",
    "add": "6235234890980269200",
    "stats": "6073308817125282940",
    "users": "6215104357789081549",
    "remove": "6237755976653477546",
    "refresh": "6235234890980269200",
}

PRODUCT_EMOJIS = {
    "welcome_rocket": "5318938025361679130",
    "arrow": "6129653943325694007",
    "mod_keys": "5472057595193743789",
    "delivery": "5368554037320900698",
    "secure_pay": "6165821484968188344",
    "best_price": "6093377734715642495",
    "india_support": "5447419223242449630",
    "tap_start": "5235570365094188078",
    "shop_bag": "5451937962629544243",
    "device_phone": "5192657890845935166",
    "product_cart": "6093562529978522804",
    "product_hat": "6129769198773083022",
    "crown": "6057728771719435723",
    "money_bag": "6210859306602995217",
    "money_spray": "6129488844782836766",
    "pin": "6131886699254388574",
    "history_icon": "6147464060305676048",
}

BUTTON_EMOJI_LABELS = {
    "shop": ("Buy Now", "🛒"),
    "order_history": ("History", "📊"),
    "profile": ("Profile", "👤"),
    "tutorial": ("How to Use", "📘"),
    "support": ("Support", "💬"),
    "warning": ("Admin Panel", "🛠"),
    "star": ("Product Item", "🎩"),
    "plan": ("Plan", "🔑"),
    "add_balance": ("Add Balance", "💰"),
    "deposit_history": ("Deposit History", "🧾"),
    "referral": ("Referral", "🎁"),
    "broadcast": ("Broadcast", "📢"),
    "add": ("Add Product", "➕"),
    "remove": ("Remove Product", "🗑"),
    "stats": ("Stats", "📈"),
    "users": ("Users", "👥"),
    "back": ("Back", "🔙"),
}

PRODUCT_EMOJI_LABELS = {
    "welcome_rocket": ("Welcome Rocket", "🚀"),
    "arrow": ("Store Arrow", "▶️"),
    "mod_keys": ("Mod Keys Icon", "🎮"),
    "delivery": ("Instant Delivery", "⚡"),
    "secure_pay": ("Secure Payment", "💯"),
    "best_price": ("Best Prices", "🔥"),
    "india_support": ("Support Flag", "🇮🇳"),
    "tap_start": ("Tap Start Icon", "💎"),
    "shop_bag": ("Shop Bag", "🛍"),
    "device_phone": ("Device Phone", "📱"),
    "product_cart": ("Product Cart", "🛒"),
    "product_hat": ("Product Hat", "🎩"),
    "crown": ("Plans Crown", "👑"),
    "money_bag": ("Money Bag", "💰"),
    "money_spray": ("Balance / Price Spray", "💸"),
    "pin": ("Pin Icon", "📌"),
    "history_icon": ("History Header Icon", "📊"),
}

# ============================================
# 🎨 EMOJI HELPERS
# ============================================

def get_button_emoji(name):
    """Get button emoji ID (checks DB override first)."""
    default_val = BUTTON_EMOJIS.get(name, "")
    if "db" in globals() and db is not None:
        val = db.get_setting(f"emoji_btn_{name}", None)
        if val is not None:
            return "" if val == "__NONE__" else val
    return default_val

def get_product_emoji(name):
    """Get product/caption emoji ID (checks DB override first)."""
    default_val = PRODUCT_EMOJIS.get(name, "")
    if "db" in globals() and db is not None:
        val = db.get_setting(f"emoji_prod_{name}", None)
        if val is not None:
            return "" if val == "__NONE__" else val
    return default_val

def tg_emoji(name, fallback="⭐"):
    eid = get_product_emoji(name)
    if eid:
        return f'<tg-emoji emoji-id="{eid}">{fallback}</tg-emoji>'
    return fallback

def rich_emoji(name, fallback="⭐"):
    eid = get_product_emoji(name)
    if eid:
        return {"type": "custom_emoji", "custom_emoji_id": eid, "alternative_text": fallback}
    return fallback

def get_device_btn_emoji(category):
    key = f"emoji_dev_{(category or '').upper().strip()}"
    if "db" in globals() and db is not None:
        val = db.get_setting(key, None)
        if val is not None:
            return "" if val == "__NONE__" else val
    return ""

def get_item_emoji(category, prod_name):
    key = f"emoji_item_{(category or '').strip()}::{(prod_name or '').strip()}"
    if "db" in globals() and db is not None:
        val = db.get_setting(key, None)
        if val is not None:
            return "" if val == "__NONE__" else val
    return get_product_emoji("product_hat")

def make_back_btn(text, callback_data):
    eid = get_button_emoji("back")
    if eid:
        return CB(text, style="danger", icon=eid, callback_data=callback_data)
    return CB(f"🔙 {text}", style="danger", callback_data=callback_data)

def parse_price_list(text):
    """
    Parse multi-line price list like:
        1 Day - 100
        3 Days - 200
        7 Days : 350
        30 Days = 800
    Returns list of (plan_name, price) tuples, or raises ValueError.
    """
    plans = []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        parts = None
        for sep in ["|", "-", "=", ":", ","]:
            if sep in line:
                left, right = line.rsplit(sep, 1)
                if left.strip() and right.strip():
                    parts = (left.strip(), right.strip())
                    break

        if not parts:
            tokens = line.rsplit(None, 1)
            if len(tokens) == 2:
                parts = (tokens[0].strip(), tokens[1].strip())

        if not parts:
            raise ValueError(
                f"Line samajh nahi aayi: '{line}'\n\n"
                "Format example:\n"
                "1 Day - 100\n"
                "3 Days - 200\n"
                "7 Days - 350"
            )

        plan_name, price_raw = parts
        price_clean = re.sub(r'[^\d.]', '', price_raw)
        if not price_clean:
            raise ValueError(f"Price samajh nahi aayi '{line}' mein. Sirf number likho, jaise: 1 Day - 100")
        try:
            price = float(price_clean)
        except ValueError:
            raise ValueError(f"Price samajh nahi aayi '{line}' mein.")
        if price <= 0:
            raise ValueError(f"Price 0 se zyada honi chahiye ('{line}').")

        plans.append((plan_name, price))

    if not plans:
        raise ValueError(
            "Kam se kam 1 plan aur price bhejo.\n\n"
            "Example:\n"
            "1 Day - 100\n"
            "7 Days - 300\n"
            "30 Days - 800"
        )
    return plans

# ============================================
# 🎨 STYLED BUTTON
# ============================================

class ColoredButton(InlineKeyboardButton):
    def __init__(self, text, style=None, icon=None, **kwargs):
        super().__init__(text, **kwargs)
        self._style = style
        self._icon = icon

    def to_dict(self, **kwargs):
        data = super().to_dict(**kwargs)
        if self._style:
            data['style'] = self._style
        if self._icon:
            data['icon_custom_emoji_id'] = self._icon
        return data

def CB(text, style="primary", icon=None, **kwargs):
    """Create colored button with premium emoji icon"""
    if "ADMIN" in text.upper() or "OWNER" in text.upper():
        style = "danger"
    return ColoredButton(text, style=style, icon=icon, **kwargs)

def get_category_emoji(category):
    """Pick a fitting icon for a product category button."""
    cat = (category or "").upper()
    if "ROOT" in cat and "NON" not in cat:
        return get_button_emoji("android_root")
    if "PC" in cat:
        return get_button_emoji("pc")
    if "IOS" in cat:
        return get_button_emoji("ios")
    return get_button_emoji("android_nonroot")

# ============================================
# SEPARATOR
# ============================================

SEP = "|||"

def encode_cb(*args):
    return SEP.join([str(arg) for arg in args])

def decode_cb(data):
    return data.split(SEP)

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================
# 🎲 RANDOM AMOUNT GENERATOR
# ============================================

def generate_random_amount(base_amount):
    decimals = [0.1, 0.3, 0.5, 0.7, 0.9]
    random_decimal = random.choice(decimals)
    
    if float(base_amount).is_integer():
        return float(base_amount) + random_decimal
    else:
        return float(base_amount)

# ============================================
# DATABASE
# ============================================

class Database:
    def __init__(self):
        self.db = DB_FILE
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                username TEXT,
                balance REAL DEFAULT 0,
                is_reseller INTEGER DEFAULT 0,
                referred_by TEXT DEFAULT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        try:
            c.execute('ALTER TABLE users ADD COLUMN is_reseller INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass

        try:
            c.execute('ALTER TABLE users ADD COLUMN referred_by TEXT DEFAULT NULL')
        except sqlite3.OperationalError:
            pass
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                user_id TEXT,
                amount REAL,
                status TEXT DEFAULT 'pending',
                utr TEXT,
                sender TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT,
                name TEXT,
                product_id TEXT,
                plan_name TEXT,
                price REAL,
                android_id TEXT DEFAULT '0b9b969bc2e7997b'
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS product_media (
                category TEXT,
                name TEXT,
                media_type TEXT,
                file_id TEXT,
                PRIMARY KEY (category, name)
            )
        ''')
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                product TEXT,
                plan TEXT,
                price REAL,
                license_key TEXT,
                date DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS referral_earnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id TEXT,
                referred_id TEXT,
                deposit_amount REAL,
                bonus_amount REAL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS deposit_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                order_id TEXT,
                amount REAL,
                utr TEXT,
                sender TEXT,
                status TEXT DEFAULT 'completed',
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')

        # Ensure order IDs (history.id) start from 1259+
        c.execute("SELECT seq FROM sqlite_sequence WHERE name = 'history'")
        seq_row = c.fetchone()
        if seq_row is None:
            c.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('history', 1258)")
        elif seq_row[0] < 1258:
            c.execute("UPDATE sqlite_sequence SET seq = 1258 WHERE name = 'history'")
        
        conn.commit()
        conn.close()
        print(" Database ready!")

    def get_setting(self, key, default=""):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT value FROM settings WHERE key = ?', (key,))
        row = c.fetchone()
        conn.close()
        return row[0] if row and row[0] is not None else default

    def set_setting(self, key, value):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, value))
        conn.commit()
        conn.close()

    def delete_setting(self, key):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('DELETE FROM settings WHERE key = ?', (key,))
        conn.commit()
        conn.close()
    
    def init_user(self, user_id, username):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        if not c.fetchone():
            c.execute('INSERT INTO users (user_id, username, balance) VALUES (?, ?, ?)',
                     (user_id, username, 0))
            conn.commit()
        conn.close()

    def get_all_user_ids(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT user_id FROM users')
        rows = c.fetchall()
        conn.close()
        return [r[0] for r in rows]

    def get_recent_users(self, limit=20):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT user_id, username, balance FROM users ORDER BY created_at DESC LIMIT ?', (limit,))
        rows = c.fetchall()
        conn.close()
        return rows

    def set_reseller(self, user_id, is_reseller: bool):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('UPDATE users SET is_reseller = ? WHERE user_id = ?', (1 if is_reseller else 0, user_id))
        conn.commit()
        changed = c.rowcount > 0
        conn.close()
        return changed

    def is_reseller(self, user_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT is_reseller FROM users WHERE user_id = ?', (user_id,))
        row = c.fetchone()
        conn.close()
        return bool(row and row[0])

    def get_resellers(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT user_id, username, balance FROM users WHERE is_reseller = 1')
        rows = c.fetchall()
        conn.close()
        return rows

    # -------- Referral System --------

    def set_referrer(self, user_id, referrer_id):
        """Set referred_by only once, for a brand new user, and never referring themselves."""
        if str(user_id) == str(referrer_id):
            return False
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT user_id FROM users WHERE user_id = ?', (referrer_id,))
        if not c.fetchone():
            conn.close()
            return False
        c.execute('''
            UPDATE users SET referred_by = ?
            WHERE user_id = ? AND (referred_by IS NULL OR referred_by = '')
        ''', (referrer_id, user_id))
        conn.commit()
        changed = c.rowcount > 0
        conn.close()
        return changed

    def get_referrer(self, user_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT referred_by FROM users WHERE user_id = ?', (user_id,))
        row = c.fetchone()
        conn.close()
        return row[0] if row and row[0] else None

    def credit_referral_bonus(self, referrer_id, referred_id, deposit_amount, commission_percent):
        bonus = round(deposit_amount * (commission_percent / 100), 2)
        if bonus <= 0:
            return 0
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (bonus, referrer_id))
        c.execute('''
            INSERT INTO referral_earnings (referrer_id, referred_id, deposit_amount, bonus_amount)
            VALUES (?, ?, ?, ?)
        ''', (referrer_id, referred_id, deposit_amount, bonus))
        conn.commit()
        conn.close()
        return bonus

    def get_referral_stats(self, user_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM users WHERE referred_by = ?', (user_id,))
        total_referred = c.fetchone()[0]
        c.execute('SELECT COALESCE(SUM(bonus_amount), 0) FROM referral_earnings WHERE referrer_id = ?', (user_id,))
        total_earned = c.fetchone()[0]
        conn.close()
        return {"total_referred": total_referred, "total_earned": total_earned}

    def get_stats(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()

        c.execute('SELECT COUNT(*) FROM users')
        total_users = c.fetchone()[0]

        c.execute('SELECT COALESCE(SUM(balance), 0) FROM users')
        total_wallet_balance = c.fetchone()[0]

        c.execute('SELECT COUNT(*) FROM orders')
        total_orders = c.fetchone()[0]

        c.execute("SELECT COUNT(*) FROM orders WHERE status = 'pending'")
        pending_orders = c.fetchone()[0]

        c.execute("SELECT COALESCE(SUM(amount), 0) FROM deposit_history WHERE status = 'completed'")
        total_deposited = c.fetchone()[0]

        c.execute('SELECT COUNT(*) FROM history')
        total_sales = c.fetchone()[0]

        c.execute('SELECT COALESCE(SUM(price), 0) FROM history')
        total_sales_value = c.fetchone()[0]

        conn.close()
        return {
            "total_users": total_users,
            "total_wallet_balance": total_wallet_balance,
            "total_orders": total_orders,
            "pending_orders": pending_orders,
            "total_deposited": total_deposited,
            "total_sales": total_sales,
            "total_sales_value": total_sales_value,
        }
    
    def get_user(self, user_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        row = c.fetchone()
        conn.close()
        return row
    
    def get_balance(self, user_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT balance FROM users WHERE user_id = ?', (user_id,))
        row = c.fetchone()
        conn.close()
        return row[0] if row else 0
    
    def update_balance(self, user_id, amount):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (amount, user_id))
        conn.commit()
        conn.close()
    
    def deduct_balance(self, user_id, amount):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?', 
                 (amount, user_id, amount))
        conn.commit()
        conn.close()
        return c.rowcount > 0
    
    def create_order(self, order_id, user_id, amount):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('INSERT INTO orders (order_id, user_id, amount) VALUES (?, ?, ?)',
                 (order_id, user_id, amount))
        conn.commit()
        conn.close()
    
    def update_order(self, order_id, status, utr="", sender=""):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            UPDATE orders SET status = ?, utr = ?, sender = ? WHERE order_id = ?
        ''', (status, utr, sender, order_id))
        conn.commit()
        conn.close()
    
    def get_order(self, order_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT * FROM orders WHERE order_id = ?', (order_id,))
        row = c.fetchone()
        conn.close()
        return row
    
    def get_pending_by_amount(self, amount):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            SELECT order_id, user_id FROM orders 
            WHERE status = 'pending' AND ABS(amount - ?) <= 0.01
            ORDER BY timestamp ASC LIMIT 1
        ''', (amount,))
        row = c.fetchone()
        conn.close()
        return row if row else None
    
    def get_all_pending(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT * FROM orders WHERE status = "pending"')
        rows = c.fetchall()
        conn.close()
        return rows
    
    def get_user_orders(self, user_id, limit=10):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            SELECT * FROM orders WHERE user_id = ? 
            ORDER BY timestamp DESC LIMIT ?
        ''', (user_id, limit))
        rows = c.fetchall()
        conn.close()
        return rows
    
    def add_history(self, user_id, product, plan, price, license_key):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            INSERT INTO history (user_id, product, plan, price, license_key)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, product, plan, price, license_key))
        history_id = c.lastrowid
        conn.commit()
        conn.close()
        return history_id

    def get_history_row(self, history_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT id, user_id, product, plan, price, license_key, date FROM history WHERE id = ?', (history_id,))
        row = c.fetchone()
        conn.close()
        return row

    def update_history_key(self, history_id, license_key):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('UPDATE history SET license_key = ? WHERE id = ?', (license_key, history_id))
        conn.commit()
        updated = c.rowcount > 0
        conn.close()
        return updated
    
    def get_history(self, user_id, limit=5):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            SELECT * FROM history WHERE user_id = ? 
            ORDER BY date DESC LIMIT ?
        ''', (user_id, limit))
        rows = c.fetchall()
        conn.close()
        return rows

    def get_order_count(self, user_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM history WHERE user_id = ?', (user_id,))
        count = c.fetchone()[0]
        conn.close()
        return count
    
    def get_products(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT DISTINCT category FROM products')
        categories = c.fetchall()
        
        products = {}
        for cat in categories:
            c.execute('SELECT DISTINCT name FROM products WHERE category = ?', (cat[0],))
            products[cat[0]] = {}
            for prod in c.fetchall():
                c.execute('SELECT id, plan_name, price FROM products WHERE category = ? AND name = ? ORDER BY price ASC', 
                         (cat[0], prod[0]))
                rows = c.fetchall()
                plans = {}
                plan_ids = {}
                for row in rows:
                    plans[row[1]] = row[2]
                    plan_ids[row[1]] = row[0]
                products[cat[0]][prod[0]] = {"plans": plans, "plan_ids": plan_ids}
        
        conn.close()
        return products

    def get_plan_by_id(self, plan_row_id):
        """Fetch full product/plan info by the products table row id (short & safe for callback_data)."""
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT category, name, plan_name, price FROM products WHERE id = ?', (plan_row_id,))
        row = c.fetchone()
        conn.close()
        if not row:
            return None
        return {
            "category": row[0], "name": row[1],
            "plan": row[2], "price": row[3]
        }

    def get_categories(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT DISTINCT category FROM products ORDER BY category')
        rows = [r[0] for r in c.fetchall()]
        conn.close()
        return rows

    def get_all_products_flat(self):
        """List of distinct (category, name) products, with how many plans each has."""
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            SELECT category, name, COUNT(*) as plan_count
            FROM products
            GROUP BY category, name
            ORDER BY category, name
        ''')
        rows = c.fetchall()
        conn.close()
        return rows

    def add_product(self, category, name, plan, price):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            INSERT INTO products (category, name, product_id, plan_name, price, android_id)
            VALUES (?, ?, '', ?, ?, '')
        ''', (category, name, plan, price))
        conn.commit()
        conn.close()

    def add_product_plans(self, category, name, plans):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.executemany('''
            INSERT INTO products (category, name, product_id, plan_name, price, android_id)
            VALUES (?, ?, '', ?, ?, '')
        ''', [(category, name, plan_name, price) for plan_name, price in plans])
        conn.commit()
        conn.close()

    def delete_product(self, category, name):
        """Delete a product (and all its plans + media) by category + name."""
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('DELETE FROM products WHERE category = ? AND name = ?', (category, name))
        deleted = c.rowcount
        c.execute('DELETE FROM product_media WHERE category = ? AND name = ?', (category, name))
        conn.commit()
        conn.close()
        return deleted

    def delete_category(self, category):
        """Delete all products, plans, and media inside a category."""
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('DELETE FROM products WHERE category = ?', (category,))
        deleted = c.rowcount
        c.execute('DELETE FROM product_media WHERE category = ?', (category,))
        conn.commit()
        conn.close()
        return deleted

    def set_product_media(self, category, name, media_type, file_id):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            INSERT OR REPLACE INTO product_media (category, name, media_type, file_id)
            VALUES (?, ?, ?, ?)
        ''', (category, name, media_type, file_id))
        conn.commit()
        conn.close()

    def get_product_media(self, category, name):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT media_type, file_id FROM product_media WHERE category = ? AND name = ?', (category, name))
        row = c.fetchone()
        conn.close()
        return row if row else None

    def delete_product_media(self, category, name):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('DELETE FROM product_media WHERE category = ? AND name = ?', (category, name))
        deleted = c.rowcount
        conn.commit()
        conn.close()
        return deleted

    def init_products(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM products')
        if c.fetchone()[0] == 0:
            products = [
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "1 Hours", 50, ""),
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "3 Hours", 80, ""),
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "6 Hours", 120, ""),
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "12 Hours", 150, ""),
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "1 DaYs", 200, ""),
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "2 DaYs", 350, ""),
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "3 DaYs", 450, ""),
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "5 DaYs", 600, ""),
                ("ANDROID NON ROOT", "BALA MOD XYZ FF", "", "7 DaYs", 800, ""),
                
                ("ANDROID NON ROOT", "DRIPCLIENT PROXY FF NONROOT", "", "1 DaYs", 100, ""),
                ("ANDROID NON ROOT", "DRIPCLIENT PROXY FF NONROOT", "", "3 DaYs", 200, ""),
                ("ANDROID NON ROOT", "DRIPCLIENT PROXY FF NONROOT", "", "7 DaYs", 300, ""),
                ("ANDROID NON ROOT", "DRIPCLIENT PROXY FF NONROOT", "", "30 DaYs", 900, ""),
                
                ("ANDROID NON ROOT", "HG CHEATS FF APKMOD", "", "1 DaYs", 90, ""),
                ("ANDROID NON ROOT", "HG CHEATS FF APKMOD", "", "7 DaYs", 300, ""),
                ("ANDROID NON ROOT", "HG CHEATS FF APKMOD", "", "10 DaYs", 400, ""),
                ("ANDROID NON ROOT", "HG CHEATS FF APKMOD", "", "30 DaYs", 800, ""),
                
                ("ANDROID NON ROOT", "SILENT CHEAT FF NONROOT", "", "1 DaYs", 80, ""),
                ("ANDROID NON ROOT", "SILENT CHEAT FF NONROOT", "", "3 DaYs", 180, ""),
                ("ANDROID NON ROOT", "SILENT CHEAT FF NONROOT", "", "7 DaYs", 280, ""),
                ("ANDROID NON ROOT", "SILENT CHEAT FF NONROOT", "", "14 DaYs", 450, ""),
                ("ANDROID NON ROOT", "SILENT CHEAT FF NONROOT", "", "28 DaYs", 700, ""),
                
                ("ANDROID ROOT", "BR MOD FF ROOT", "", "1 DaYs", 100, ""),
                ("ANDROID ROOT", "BR MOD FF ROOT", "", "7 DaYs", 300, ""),
                ("ANDROID ROOT", "BR MOD FF ROOT", "", "15 DaYs", 500, ""),
                ("ANDROID ROOT", "BR MOD FF ROOT", "", "30 DaYs", 800, ""),
                
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "1 DaYs BRUTAL", 100, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "1 DaYs SAFE", 90, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "3 DaYs BRUTAL", 200, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "3 DaYs SAFE", 180, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "7 DaYs BRUTAL", 350, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "7 DaYs SAFE", 300, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "14 DaYs BRUTAL", 550, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "14 DaYs SAFE", 500, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "28 DaYs BRUTAL", 800, ""),
                ("ANDROID ROOT", "SILENT CHEAT FF ROOT", "", "28 DaYs SAFE", 750, ""),
                
                ("ANDROID ROOT", "XYZ CHEATS FF ROOT", "", "1 Days", 100, ""),
                ("ANDROID ROOT", "XYZ CHEATS FF ROOT", "", "3 Days", 200, ""),
                
                ("PC", "BR MOD FF PC VERSION", "", "1 Day Pc Aim Silent", 150, ""),
                ("PC", "BR MOD FF PC VERSION", "", "1 Day Pc Modmenu x86", 120, ""),
                ("PC", "BR MOD FF PC VERSION", "", "10 Day Pc Modmenu x86", 300, ""),
                ("PC", "BR MOD FF PC VERSION", "", "30 Day Pc Modmenu x86", 500, ""),
                
                ("IOS", "FLUORITE IOS FF", "", "1 DAYs", 150, ""),
                ("IOS", "FLUORITE IOS FF", "", "7 DAYs", 400, ""),
                ("IOS", "FLUORITE IOS FF", "", "30 DAYs", 800, ""),
                
                ("IOS", "MIGUL IPHONE IOS FF", "", "1 DaYs Basic", 100, ""),
                ("IOS", "MIGUL IPHONE IOS FF", "", "1 DaYs PRO", 150, ""),
                ("IOS", "MIGUL IPHONE IOS FF", "", "7 DaYs Basic", 300, ""),
                ("IOS", "MIGUL IPHONE IOS FF", "", "7 DaYs PRO", 400, ""),
                ("IOS", "MIGUL IPHONE IOS FF", "", "30 DaYs Basic", 600, ""),
                ("IOS", "MIGUL IPHONE IOS FF", "", "30 DaYs PRO", 800, ""),
            ]
            c.executemany('''
                INSERT INTO products (category, name, product_id, plan_name, price, android_id)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', products)
            conn.commit()
            print(f" {len(products)} products initialized!")
        conn.close()
    
    def add_deposit_history(self, user_id, order_id, amount, utr="", sender="", status="completed"):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            INSERT INTO deposit_history (user_id, order_id, amount, utr, sender, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, order_id, amount, utr, sender, status))
        conn.commit()
        conn.close()
    
    def get_deposit_history(self, user_id, limit=10):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        c.execute('''
            SELECT order_id, amount, utr, sender, status, timestamp 
            FROM deposit_history 
            WHERE user_id = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (user_id, limit))
        rows = c.fetchall()
        conn.close()
        return rows

# ============================================
# QR CODE GENERATOR
# ============================================

def generate_upi_qr(upi_id, amount, ref_code):
    try:
        original_amount = float(amount)
        final_amount = generate_random_amount(original_amount)
        final_amount = round(final_amount, 2)
        
        upi_url = f"upi://pay?pa={upi_id}&pn=Store&am={final_amount}&tr={ref_code}&tn={ref_code}&cu=INR"
        
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(upi_url)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        bio = io.BytesIO()
        img.save(bio, format='PNG')
        bio.seek(0)
        
        return bio, final_amount
        
    except Exception as e:
        logger.error(f"QR generation error: {e}")
        raise Exception(f"QR generate nahi ho paaya: {e}")

def get_active_upi():
    if "db" in globals() and db is not None:
        val = db.get_setting("upi_id", "").strip()
        if val:
            return val
    return RECEIVER_UPI

def generate_exact_upi_qr(upi_id, amount, ref_code):
    try:
        amt = float(amount)
        amt_str = f"{amt:.0f}" if amt.is_integer() else f"{amt:.2f}"
        upi_url = f"upi://pay?pa={upi_id}&pn=Store&am={amt_str}&tr={ref_code}&tn={ref_code}&cu=INR"
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(upi_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        bio = io.BytesIO()
        img.save(bio, format='PNG')
        bio.seek(0)
        return bio, amt_str
    except Exception as e:
        logger.error(f"Exact QR generation error: {e}")
        raise Exception(f"QR generate nahi ho paaya: {e}")

def generate_ref_code():
    return "DBX-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))

# ============================================
# 📧 AUTO-PAYMENT MONITOR
# ============================================

class EmailMonitor:
    def __init__(self, db, bot):
        self.db = db
        self.bot = bot
        self.running = False
        self.thread = None
        self.GMAIL_USER = GMAIL_USER
        self.APP_PASSWORD = APP_PASSWORD
    
    def start(self):
        if not self.GMAIL_USER or not self.APP_PASSWORD:
            print(" Gmail not configured!")
            return
        self.running = True
        self.thread = threading.Thread(target=self._monitor, daemon=True)
        self.thread.start()
        print(" Auto-payment monitor started!")
    
    def stop(self):
        self.running = False
    
    def _monitor(self):
        auth_failed_logged = False
        while self.running:
            sleep_for = 10
            try:
                ok = self._check_emails()
                if ok is False:
                    if not auth_failed_logged:
                        print("Gmail auth failed — pausing email checks for 5 min (update APP_PASSWORD env var).")
                        auth_failed_logged = True
                    sleep_for = 300
                else:
                    auth_failed_logged = False
            except Exception as e:
                print(f"Monitor error: {e}")
            time.sleep(sleep_for)
    
    def _check_emails(self):
        try:
            mail = imaplib.IMAP4_SSL("imap.gmail.com")
            mail.login(self.GMAIL_USER, self.APP_PASSWORD)
            mail.select("INBOX")
            
            status, messages = mail.search(None, 'UNSEEN')
            if status == 'OK':
                for num in messages[0].split():
                    status, data = mail.fetch(num, '(RFC822)')
                    if status == 'OK':
                        msg = email.message_from_bytes(data[0][1])
                        self._process_email(msg)
                        mail.store(num, '+FLAGS', '\\Seen')
            
            mail.close()
            mail.logout()
            return True
        except Exception as e:
            if "AUTHENTICATIONFAILED" in str(e):
                return False
            print(f"Email error: {e}")
            return True
    
    def _process_email(self, msg):
        try:
            subject = str(msg.get("Subject", ""))
            if not any(k in subject.lower() for k in ['credit', 'credited', 'received', 'upi', 'payment']):
                return
            
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                        break
            else:
                body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
            
            amount_match = re.search(r'(?:Rs\.?|₹|INR)\s*([\d,]+\.?\d*)', body, re.IGNORECASE)
            utr_match = re.search(r'(?:UTR|Transaction ID|Ref No|Txn ID|RRN)\s*:?\s*([A-Z0-9]+)', body, re.IGNORECASE)
            sender_match = re.search(r'(?:From|Sender|Credited to|Paid by|Name)\s*:?\s*([A-Za-z\s\.]+)', body, re.IGNORECASE)
            
            if amount_match:
                amount = float(amount_match.group(1).replace(',', ''))
                utr = utr_match.group(1).strip() if utr_match else 'N/A'
                sender = sender_match.group(1).strip() if sender_match else 'Unknown'
                
                print(f" Auto-payment: ₹{amount:.2f} | UTR: {utr}")
                
                result = self.db.get_pending_by_amount(amount)
                
                if result:
                    order_id, user_id = result
                    self.db.update_order(order_id, 'completed', utr, sender)
                    self.db.update_balance(user_id, amount)
                    self.db.add_deposit_history(user_id, order_id, amount, utr, sender)
                    print(f" Order {order_id} COMPLETED (Exact match)!")
                    
                    try:
                        self._send_user_success(user_id, order_id, amount, utr, sender)
                    except:
                        pass
                    self._credit_referral(user_id, amount)
                    return
                
                pending = self.db.get_all_pending()
                if pending:
                    closest = None
                    closest_diff = float('inf')
                    for p in pending:
                        diff = abs(p[2] - amount)
                        if diff < closest_diff:
                            closest_diff = diff
                            closest = p
                    
                    if closest and closest_diff <= 0.5:
                        order_id, user_id, order_amount = closest[0], closest[1], closest[2]
                        self.db.update_order(order_id, 'completed', utr, sender)
                        self.db.update_balance(user_id, amount)
                        self.db.add_deposit_history(user_id, order_id, amount, utr, sender)
                        print(f" Auto-matched (fuzzy): {order_id} (diff: {closest_diff:.2f})")
                        
                        try:
                            self._send_user_success(user_id, order_id, amount, utr, sender)
                        except:
                            pass
                        self._credit_referral(user_id, amount)
                        return
                    
                    print(f" No pending order found for ₹{amount:.2f}")
                
        except Exception as e:
            print(f"Process error: {e}")
    
    def _send_user_success(self, user_id, order_id, amount, utr, sender):
        msg = f"""
✅ <b>PAYMENT AUTO-VERIFIED!</b>
━━━━━━━━━━━━━━━━━━
🆔 <b>Order ID:</b> <code>{order_id}</code>
💰 <b>Amount:</b> ₹{amount:.2f}
🧾 <b>UTR:</b> <code>{utr}</code>
👤 <b>Sender:</b> {sender}
━━━━━━━━━━━━━━━━━━
💰 ₹{amount:.2f} added to your wallet!
"""
        try:
            requests.post(
                f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                json={"chat_id": int(user_id), "text": msg, "parse_mode": "HTML"},
                timeout=10
            )
        except:
            pass

    def _credit_referral(self, referred_user_id, deposit_amount):
        try:
            referrer_id = self.db.get_referrer(referred_user_id)
            if not referrer_id:
                return
            bonus = self.db.credit_referral_bonus(referrer_id, referred_user_id, deposit_amount, REFERRAL_COMMISSION_PERCENT)
            if bonus and bonus > 0:
                print(f" Referral bonus: ₹{bonus:.2f} to {referrer_id} (from {referred_user_id}'s ₹{deposit_amount:.2f} deposit)")
                msg = (
                    f"🎉 <b>REFERRAL BONUS!</b>\n\n"
                    f"Aapke referral se ek user ne ₹{deposit_amount:.2f} deposit kiya.\n"
                    f"💰 <b>₹{bonus:.2f}</b> aapke wallet mein add ho gaye!"
                )
                try:
                    requests.post(
                        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                        json={"chat_id": int(referrer_id), "text": msg, "parse_mode": "HTML"},
                        timeout=10
                    )
                except:
                    pass
        except Exception as e:
            logger.warning(f"Referral credit failed: {e}")

# ============================================
# 🔵 KEYBOARDS - ONLY PREMIUM EMOJIS IN BUTTONS
# ============================================

def get_co_owners():
    if "db" not in globals() or db is None:
        return []
    raw = db.get_setting("co_owners", "[]")
    try:
        items = json.loads(raw)
        return sorted({str(x).strip() for x in items if str(x).strip().isdigit() and str(x).strip() != str(ADMIN_ID)})
    except Exception:
        return []

def get_owner_ids():
    ids = {str(ADMIN_ID)}
    ids.update(get_co_owners())
    return sorted(ids)

def is_owner(user_id):
    return str(user_id) in set(get_owner_ids())

def save_co_owners(co_list):
    clean = sorted({str(x).strip() for x in co_list if str(x).strip().isdigit() and str(x).strip() != str(ADMIN_ID)})
    db.set_setting("co_owners", json.dumps(clean))

def resolve_url(val):
    v = (val or "").strip()
    if not v:
        return None
    if v.startswith(("http://", "https://")):
        return v
    if v.startswith("@") and len(v) > 1:
        return f"https://t.me/{v[1:]}"
    if v.startswith("t.me/"):
        return f"https://{v}"
    return None

def make_link_button(text, style, setting_key, fallback_cb, icon=None, default_val=""):
    url = resolve_url(db.get_setting(setting_key, default_val))
    if url:
        return CB(text, style=style, icon=icon, url=url)
    return CB(text, style=style, icon=icon, callback_data=fallback_cb)

def get_main_menu_keyboard(is_admin=False):
    rows = [
        [CB("Buy Now", style="primary", icon=get_button_emoji("shop"), callback_data="menu_shop")],
        [CB("History", style="primary", icon=get_button_emoji("order_history"), callback_data="menu_history"),
         CB("Profile", style="success", icon=get_button_emoji("profile"), callback_data="menu_profile")],
        [make_link_button("How to Use", "primary", "how_to_use_link", "menu_tutorial", icon=get_button_emoji("tutorial")),
         make_link_button("Support", "primary", "support_link", "menu_support", icon=get_button_emoji("support"), default_val="@Karan")],
    ]
    if is_admin:
        rows.append([CB("Admin Panel", style="danger", icon=get_button_emoji("warning"), callback_data="admin_panel")])
    return InlineKeyboardMarkup(rows)

def get_admin_panel_keyboard():
    return InlineKeyboardMarkup([
        [CB("Broadcast", style="primary", callback_data="admin_broadcast")],
        [CB("Add Product", style="success", callback_data="admin_addproduct"),
         CB("Remove Product", style="danger", callback_data="admin_removeproduct")],
        [CB("Remove Category", style="danger", callback_data="admin_removecategory")],
        [CB("Set Video", style="primary", callback_data="admin_setvideo"),
         CB("Welcome Media", style="primary", callback_data="admin_welcomemedia")],
        [CB("Change Links", style="primary", callback_data="admin_changelinks"),
         CB("Change UPI ID", style="success", callback_data="admin_changeupi")],
        [CB("Emoji IDs", style="primary", callback_data="admin_emojis"),
         CB("Make Owner", style="primary", callback_data="admin_owners")],
        [CB("Get Data", style="success", callback_data="admin_getdata"),
         CB("Upload Data", style="primary", callback_data="admin_restoredata")],
        [CB("Stats", style="primary", callback_data="admin_stats"),
         CB("Users", style="primary", callback_data="admin_users")],
        [CB("Back to Menu", style="danger", callback_data="back_to_menu")]
    ])

def get_addproduct_category_keyboard():
    default_cats = ["ANDROID NON ROOT", "ANDROID ROOT", "PC", "IOS"]
    existing = db.get_categories()
    cats = list(dict.fromkeys(default_cats + existing))
    rows = []
    for i in range(0, len(cats), 2):
        row = []
        for cat in cats[i:i + 2]:
            row.append(CB(cat, style="primary", icon=get_category_emoji(cat), callback_data=encode_cb("admin_addprod_cat", cat)))
        rows.append(row)
    rows.append([CB("➕ New Category", style="success", icon=get_button_emoji("add"), callback_data="admin_addprod_newcat")])
    rows.append([CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")])
    return InlineKeyboardMarkup(rows)

def get_numeric_keypad():
    return InlineKeyboardMarkup([
        [CB("1", style="primary", callback_data="kp_1"), 
         CB("2", style="primary", callback_data="kp_2"), 
         CB("3", style="primary", callback_data="kp_3")],
        [CB("4", style="primary", callback_data="kp_4"), 
         CB("5", style="primary", callback_data="kp_5"), 
         CB("6", style="primary", callback_data="kp_6")],
        [CB("7", style="primary", callback_data="kp_7"), 
         CB("8", style="primary", callback_data="kp_8"), 
         CB("9", style="primary", callback_data="kp_9")],
        [CB("Clear", style="danger", icon=get_button_emoji("clear"), callback_data="kp_clear"),
         CB("0", style="primary", callback_data="kp_0"),
         CB("Confirm", style="success", icon=get_button_emoji("confirm"), callback_data="kp_confirm")],
        [CB("BACK", style="danger", icon=get_button_emoji("back"), callback_data="back_to_menu")]
    ])

def get_verify_button(order_id):
    return InlineKeyboardMarkup([
        [CB("Verify Payment", style="success", icon=get_button_emoji("confirm"), callback_data=f"verify_{order_id}")],
        [CB("Cancel", style="danger", icon=get_button_emoji("cancel"), callback_data="menu_add_balance")]
    ])

def get_back_button():
    return InlineKeyboardMarkup([
        [CB("Back", style="primary", icon=get_button_emoji("back"), callback_data="back_to_menu")]
    ])

# ============================================
# 📢 BROADCAST
# ============================================

async def broadcast_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if not is_owner(user_id):
        await update.message.reply_text("❌ You are not authorized!")
        return

    context.user_data["awaiting_broadcast"] = True
    await update.message.reply_text(
        "📢 <b>Broadcast Mode ON</b>\n\n"
        "Ab jo bhi message bhejoge (text, photo, video, voice, audio, document, sticker — kuch bhi) "
        "wo sabhi users ko bhej diya jaayega.\n\n"
        "Cancel karne ke liye /cancel bhejo.",
        parse_mode="HTML"
    )

async def broadcast_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if not is_owner(user_id):
        return
    flags = [
        "awaiting_broadcast",
        "awaiting_addprod_cat",
        "awaiting_addprod_name",
        "awaiting_addprod_prices",
        "awaiting_addprod_video",
        "awaiting_setvideo_target",
        "awaiting_setlink_key",
        "awaiting_setemoji_target",
        "awaiting_change_upi",
        "awaiting_welcome_media",
        "awaiting_add_owner",
        "awaiting_remove_owner",
        "awaiting_restore_db",
        "awaiting_sendkey_id",
    ]
    was_active = any(context.user_data.get(f) for f in flags)
    for f in flags:
        context.user_data.pop(f, None)
    context.user_data.pop("new_prod_cat", None)
    context.user_data.pop("new_prod_name", None)
    context.user_data.pop("new_prod_plans", None)
    if was_active:
        await update.message.reply_text("❌ Cancelled.")

async def handle_admin_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if not is_owner(user_id):
        return

    # -------- Make Owner (Add Co-Owner) --------
    if context.user_data.get("awaiting_add_owner"):
        context.user_data.pop("awaiting_add_owner", None)
        new_id = (update.message.text or "").strip()
        if not new_id.isdigit():
            await update.message.reply_text(
                "❌ Invalid User ID! Sirf numeric Telegram User ID bhejo (e.g. <code>1234567890</code>).",
                reply_markup=InlineKeyboardMarkup([[CB("🔙 Back", style="primary", callback_data="admin_owners")]]),
                parse_mode="HTML"
            )
            return
        if new_id == str(ADMIN_ID):
            await update.message.reply_text("ℹ️ Ye already Main Owner hai!")
            return
        co = get_co_owners()
        if new_id not in co:
            co.append(new_id)
            save_co_owners(co)
        try:
            await context.bot.send_message(
                chat_id=int(new_id),
                text="👑 <b>Congratulations!</b> Aapko <b>DUSHYANT STORE</b> bot ka <b>Owner</b> bana diya gaya hai. /start ya /admin bhejkar Admin Panel kholo!",
                parse_mode="HTML"
            )
        except Exception:
            pass
        await update.message.reply_text(
            f"✅ User <code>{new_id}</code> ab bot ka <b>Owner</b> hai!",
            reply_markup=InlineKeyboardMarkup([[CB("👑 Manage Owners", style="primary", callback_data="admin_owners")],
                                               [CB("Admin Panel", style="danger", callback_data="admin_panel")]]),
            parse_mode="HTML"
        )
        return

    # -------- Remove Co-Owner --------
    if context.user_data.get("awaiting_remove_owner"):
        context.user_data.pop("awaiting_remove_owner", None)
        rem_id = (update.message.text or "").strip()
        if rem_id == str(ADMIN_ID):
            await update.message.reply_text("❌ Main Owner ko remove nahi kiya ja sakta!")
            return
        co = get_co_owners()
        if rem_id not in co:
            await update.message.reply_text(
                f"❌ User <code>{html.escape(rem_id)}</code> co-owner list mein nahi hai.",
                reply_markup=InlineKeyboardMarkup([[CB("🔙 Back", style="primary", callback_data="admin_owners")]]),
                parse_mode="HTML"
            )
            return
        co.remove(rem_id)
        save_co_owners(co)
        await update.message.reply_text(
            f"✅ User <code>{rem_id}</code> ka owner access hata diya gaya!",
            reply_markup=InlineKeyboardMarkup([[CB("👑 Manage Owners", style="primary", callback_data="admin_owners")]]),
            parse_mode="HTML"
        )
        return

    # -------- Set Welcome Banner Media --------
    if context.user_data.get("awaiting_welcome_media"):
        media_type, file_id = extract_media(update.message)
        if not media_type:
            await update.message.reply_text(
                "❌ Please ek <b>PHOTO</b>, <b>VIDEO</b>, ya <b>GIF</b> bhejo! (Cancel: /cancel)",
                parse_mode="HTML"
            )
            return
        context.user_data.pop("awaiting_welcome_media", None)
        db.set_setting("welcome_media_type", media_type)
        db.set_setting("welcome_media_file_id", file_id)
        await update.message.reply_text(
            f"✅ <b>Welcome {media_type.upper()} Saved!</b>\n\nAb /start aur Back to Menu par yehi media dikhega!",
            reply_markup=InlineKeyboardMarkup([[CB("Back to Admin Panel", style="danger", callback_data="admin_panel")]]),
            parse_mode="HTML"
        )
        return

    # -------- Restore SQLite DB Backup --------
    if context.user_data.get("awaiting_restore_db"):
        doc = update.message.document
        if not doc or not (doc.file_name or "").lower().endswith(".db"):
            await update.message.reply_text(
                "❌ Please apni backup <code>store_data.db</code> file bhejo! (Cancel: /cancel)",
                parse_mode="HTML"
            )
            return
        context.user_data.pop("awaiting_restore_db", None)
        tmp_path = DB_FILE + ".restore_tmp"
        try:
            tg_file = await context.bot.get_file(doc.file_id)
            await tg_file.download_to_drive(tmp_path)
            # Validate SQLite DB structure
            test_conn = sqlite3.connect(tmp_path)
            tc = test_conn.cursor()
            tables = {r[0] for r in tc.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            test_conn.close()
            if not {"users", "products", "history"}.issubset(tables):
                os.remove(tmp_path)
                await update.message.reply_text("❌ Invalid backup file! Required tables missing.")
                return
            # Backup current DB safely, then swap
            if os.path.isfile(DB_FILE):
                import shutil
                shutil.copy2(DB_FILE, DB_FILE + ".bak")
            os.replace(tmp_path, DB_FILE)
            db._init_db()
            stats = db.get_stats()
            await update.message.reply_text(
                f"✅ <b>DATA RESTORED!</b>\n\n"
                f"👥 <b>Users:</b> {stats['total_users']}\n"
                f"📦 <b>Products:</b> {len(db.get_all_products_flat())}\n"
                f"🧾 <b>Orders/History:</b> {stats['total_sales']}\n\n"
                f"Saare Emoji IDs, Links, UPI, Co-Owners, aur Videos wapas aa gaye!",
                reply_markup=InlineKeyboardMarkup([[CB("Admin Panel", style="danger", callback_data="admin_panel")]]),
                parse_mode="HTML"
            )
        except Exception as e:
            if os.path.isfile(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
            await update.message.reply_text(f"❌ Restore fail ho gaya: {e}")
        return

    # -------- Manual Key Delivery --------
    if context.user_data.get("awaiting_sendkey_id"):
        history_id = context.user_data.pop("awaiting_sendkey_id")
        key_text = (update.message.text or "").strip()
        if not key_text:
            await update.message.reply_text("❌ Key text khaali nahi ho sakta.")
            return
        row = db.get_history_row(history_id)
        if not row:
            await update.message.reply_text("❌ Order nahi mila.")
            return
        _, target_uid, prod_name, plan_name, price, old_key, _ = row
        db.update_history_key(history_id, key_text)
        try:
            await context.bot.send_message(
                chat_id=int(target_uid),
                text=(
                    f"✅ <b>ORDER DELIVERED!</b>\n\n"
                    f"🆔 <b>Order:</b> #{history_id}\n"
                    f"📦 <b>Product:</b> {html.escape(str(prod_name))}\n"
                    f"⏳ <b>Validity:</b> {html.escape(str(plan_name))}\n"
                    f"💰 <b>Price:</b> ₹{price}\n\n"
                    f"🔑 <b>YOUR KEY:</b>\n"
                    f"<code>{html.escape(key_text)}</code>"
                ),
                parse_mode="HTML"
            )
            await update.message.reply_text(
                f"✅ Key user <code>{target_uid}</code> ko bhej di gayi!\n"
                f"🆔 Order: #{history_id}",
                parse_mode="HTML"
            )
        except Exception as e:
            await update.message.reply_text(
                f"⚠️ Key history mein save ho gayi, par user ko DM nahi gaya: {e}"
            )
        return

    # -------- Easy Add Product Wizard: New Category --------
    if context.user_data.get("awaiting_addprod_cat"):
        cat = (update.message.text or "").strip().upper()
        if not cat:
            await update.message.reply_text("❌ Category name khaali nahi ho sakta. Dobara likho:")
            return
        if len(f"cat{SEP}{cat}".encode("utf-8")) > 60:
            await update.message.reply_text("❌ Category name thoda chhota rakho (max ~45 letters).")
            return
        context.user_data.pop("awaiting_addprod_cat", None)
        context.user_data["new_prod_cat"] = cat
        context.user_data["awaiting_addprod_name"] = True
        await update.message.reply_text(
            f"✅ Category: <b>{html.escape(cat)}</b>\n\n"
            f"📦 <b>Step 2/4:</b> Ab <b>product ka naam</b> likho:\n"
            f"Example: <code>BALA MOD FF</code>\n\n"
            f"Cancel karne ke liye /cancel bhejo.",
            parse_mode="HTML"
        )
        return

    # -------- Easy Add Product Wizard: Product Name --------
    if context.user_data.get("awaiting_addprod_name"):
        name = (update.message.text or "").strip()
        if not name:
            await update.message.reply_text("❌ Product name khaali nahi ho sakta. Dobara likho:")
            return
        cat = context.user_data.get("new_prod_cat", "ANDROID NON ROOT")
        if len(f"prod{SEP}{cat}{SEP}{name}".encode("utf-8")) > 62:
            await update.message.reply_text(
                "❌ Product name thoda chhota rakho (Telegram button limit ki wajah se)."
            )
            return
        context.user_data.pop("awaiting_addprod_name", None)
        context.user_data["new_prod_name"] = name
        context.user_data["awaiting_addprod_prices"] = True
        await update.message.reply_text(
            f"📂 Category: <b>{html.escape(cat)}</b>\n"
            f"📦 Product: <b>{html.escape(name)}</b>\n\n"
            f"💰 <b>Step 3/4:</b> Ab <b>price list</b> bhejo — har line mein <code>PLAN - PRICE</code>:\n\n"
            f"Example:\n"
            f"<code>1 Day - 100\n"
            f"3 Days - 200\n"
            f"7 Days - 350\n"
            f"30 Days - 800</code>\n\n"
            f"Cancel karne ke liye /cancel bhejo.",
            parse_mode="HTML"
        )
        return

    # -------- Easy Add Product Wizard: Price List -> Ask Video --------
    if context.user_data.get("awaiting_addprod_prices"):
        text = (update.message.text or "").strip()
        try:
            plans = parse_price_list(text)
        except ValueError as e:
            await update.message.reply_text(
                f"❌ {e}\n\nDobara price list bhejo ya /cancel karo."
            )
            return

        cat = context.user_data.get("new_prod_cat", "ANDROID NON ROOT")
        name = context.user_data.get("new_prod_name", "")
        context.user_data.pop("awaiting_addprod_prices", None)
        context.user_data["new_prod_plans"] = plans
        context.user_data["awaiting_addprod_video"] = True

        plan_lines = "\n".join(
            f"• {html.escape(p)} — <b>₹{pr:.0f}</b>" if pr.is_integer() else f"• {html.escape(p)} — <b>₹{pr:.2f}</b>"
            for p, pr in plans
        )
        keyboard = [[CB("⏭ Skip (No Video)", style="primary", callback_data="admin_addprod_skipvideo")]]
        await update.message.reply_text(
            f"📂 <b>Category:</b> {html.escape(cat)}\n"
            f"📦 <b>Product:</b> {html.escape(name)}\n"
            f"💰 <b>Plans ({len(plans)}):</b>\n{plan_lines}\n\n"
            f"🎬 <b>Step 4/4 (Optional):</b> Ab is product ka demo <b>VIDEO</b> (ya photo / GIF) bhejo!\n"
            f"Agar video nahi lagana hai to <b>Skip</b> dabao.",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        return

    # -------- Easy Add Product Wizard: Video / Media --------
    if context.user_data.get("awaiting_addprod_video"):
        media_type, file_id = extract_media(update.message)
        if not media_type:
            await update.message.reply_text(
                "❌ Please ek <b>VIDEO</b>, <b>GIF</b>, ya <b>PHOTO</b> bhejo — ya upar <b>Skip</b> button dabao.",
                parse_mode="HTML"
            )
            return

        cat = context.user_data.pop("new_prod_cat", "ANDROID NON ROOT")
        name = context.user_data.pop("new_prod_name", "")
        plans = context.user_data.pop("new_prod_plans", [])
        context.user_data.pop("awaiting_addprod_video", None)

        try:
            db.add_product_plans(cat, name, plans)
            db.set_product_media(cat, name, media_type, file_id)
            plan_lines = "\n".join(
                f"• {html.escape(p)} — <b>₹{pr:.0f}</b>" if pr.is_integer() else f"• {html.escape(p)} — <b>₹{pr:.2f}</b>"
                for p, pr in plans
            )
            keyboard = [
                [CB("➕ Add Another Product", style="success", icon=get_button_emoji("add"), callback_data="admin_addproduct")],
                [CB("Back to Admin Panel", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]
            ]
            await update.message.reply_text(
                f"✅ <b>Product + {media_type.upper()} Added!</b>\n\n"
                f"📂 <b>Category:</b> {html.escape(cat)}\n"
                f"📦 <b>Product:</b> {html.escape(name)}\n"
                f"🎬 <b>Media:</b> {media_type.upper()} attached\n\n"
                f"💰 <b>Price List ({len(plans)} plan):</b>\n{plan_lines}",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"add_product DB error: {e}")
            await update.message.reply_text(f"❌ Product save nahi ho paya: {e}")
        return

    # -------- Change UPI ID --------
    if context.user_data.get("awaiting_change_upi"):
        context.user_data.pop("awaiting_change_upi", None)
        upi = (update.message.text or "").strip()
        if not upi or "@" not in upi or " " in upi:
            await update.message.reply_text(
                "❌ Invalid UPI ID! Example: <code>name@ybl</code> ya <code>name@fam</code>",
                reply_markup=InlineKeyboardMarkup([[CB("🔙 Back", style="primary", callback_data="admin_changeupi")]]),
                parse_mode="HTML"
            )
            return
        db.set_setting("upi_id", upi)
        await update.message.reply_text(
            f"✅ <b>UPI ID Updated!</b>\n\n"
            f"💳 <b>New UPI ID:</b> <code>{html.escape(upi)}</code>\n\n"
            f"Ab saare naye QR codes isi UPI ID se banenge!",
            reply_markup=InlineKeyboardMarkup([[CB("Back to Admin Panel", style="danger", callback_data="admin_panel")]]),
            parse_mode="HTML"
        )
        return

    # -------- Change Emoji ID --------
    if context.user_data.get("awaiting_setemoji_target"):
        group, key, label_txt, back_cb = context.user_data.pop("awaiting_setemoji_target")
        val = (update.message.text or "").strip()
        if not val.isdigit() or len(val) < 10:
            await update.message.reply_text(
                "❌ Invalid Emoji ID! Sirf numbers wali Telegram custom emoji ID bhejo (e.g. <code>6131886699254388574</code>).",
                reply_markup=InlineKeyboardMarkup([[CB("🔙 Back", style="primary", callback_data=back_cb)]]),
                parse_mode="HTML"
            )
            return
        db.set_setting(f"emoji_{group}_{key}", val)
        keyboard = [
            [CB("🔙 Back to List", style="primary", callback_data=back_cb)],
            [CB("Admin Panel", style="danger", callback_data="admin_panel")]
        ]
        await update.message.reply_text(
            f"✅ <b>Emoji ID Updated!</b>\n\n"
            f"🎨 <b>Button:</b> {html.escape(label_txt)}\n"
            f"🆔 <b>New ID:</b> <code>{val}</code>",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        return

    # -------- Change Links Setting --------
    if context.user_data.get("awaiting_setlink_key"):
        link_key = context.user_data.pop("awaiting_setlink_key")
        val = (update.message.text or "").strip()
        if not val:
            await update.message.reply_text("❌ Link / username khaali nahi ho sakta.")
            return
        db.set_setting(link_key, val)
        labels = {
            "support_link": "Support Link / Username",
            "pay_proof_link": "Pay Proof Link",
            "how_to_use_link": "How to Use Link",
        }
        keyboard = [[CB("Back to Change Links", style="primary", callback_data="admin_changelinks")],
                    [CB("Back to Admin Panel", style="danger", callback_data="admin_panel")]]
        await update.message.reply_text(
            f"✅ <b>{labels.get(link_key, link_key)} updated!</b>\n\n"
            f"🔗 New value: <code>{html.escape(val)}</code>",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        return

    # -------- Set / Update Video for Existing Product --------
    if context.user_data.get("awaiting_setvideo_target"):
        media_type, file_id = extract_media(update.message)
        if not media_type:
            await update.message.reply_text(
                "❌ Please ek <b>VIDEO</b>, <b>GIF</b>, ya <b>PHOTO</b> bhejo! (Cancel: /cancel)",
                parse_mode="HTML"
            )
            return
        cat, name = context.user_data.pop("awaiting_setvideo_target")
        db.set_product_media(cat, name, media_type, file_id)
        keyboard = [[CB("Back to Admin Panel", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]]
        await update.message.reply_text(
            f"✅ <b>{media_type.upper()} Saved!</b>\n\n"
            f"📦 <b>Product:</b> {html.escape(name)}\n"
            f"📂 <b>Category:</b> {html.escape(cat)}",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        return

    if not context.user_data.get("awaiting_broadcast"):
        if update.message.photo and context.user_data.get("pending_proof_order_id"):
            await handle_payment_screenshot(update, context)
        return

    context.user_data["awaiting_broadcast"] = False

    user_ids = db.get_all_user_ids()
    total = len(user_ids)
    sent = 0
    failed = 0

    status_msg = await update.message.reply_text(f"⏳ Broadcasting to {total} users...")

    for uid in user_ids:
        try:
            await context.bot.copy_message(
                chat_id=int(uid),
                from_chat_id=update.effective_chat.id,
                message_id=update.message.message_id
            )
            sent += 1
        except Exception as e:
            failed += 1
            logger.warning(f"Broadcast failed for {uid}: {e}")
        await asyncio.sleep(0.05)

    await status_msg.edit_text(
        f"✅ <b>Broadcast Complete!</b>\n\n"
        f"📤 Sent: {sent}\n"
        f"❌ Failed: {failed}\n"
        f"👥 Total: {total}",
        parse_mode="HTML"
    )

# ============================================
# BOT HANDLERS
# ============================================

def get_welcome_text(user):
    name = html.escape(user.first_name or user.username or "User")
    return (
        f'{tg_emoji("welcome_rocket", "🚀")} <b>WELCOME,</b> {name}\n\n'
        f'<blockquote>{tg_emoji("arrow", "▶️")} ═══ <b>DUSHYANT STORE</b> ═══ {tg_emoji("arrow", "◀️")}</blockquote>\n\n'
        f'<blockquote>'
        f'{tg_emoji("mod_keys", "🎮")} Premium All Best Mod Keys\n'
        f'{tg_emoji("delivery", "⚡")} Instant Delivery 24/7\n'
        f'{tg_emoji("secure_pay", "💯")} 100% Secure Payment\n'
        f'{tg_emoji("best_price", "🔥")} Best Prices Guaranteed\n'
        f'{tg_emoji("india_support", "🇮🇳")} Active Support For Set-Up'
        f'</blockquote>\n\n'
        f'──────────────────\n\n'
        f'{tg_emoji("tap_start", "💎")} Tap BUY NOW to Start!'
    )

def has_welcome_media():
    if "db" in globals() and db is not None:
        if db.get_setting("welcome_media_type", "") and db.get_setting("welcome_media_file_id", ""):
            return True
    return bool(WELCOME_BANNER)

async def send_welcome(bot, chat_id, user, is_admin=False):
    text = get_welcome_text(user)
    markup = get_main_menu_keyboard(is_admin=is_admin)
    wm_type = db.get_setting("welcome_media_type", "").strip() if ("db" in globals() and db is not None) else ""
    wm_fid = db.get_setting("welcome_media_file_id", "").strip() if ("db" in globals() and db is not None) else ""
    if wm_type and wm_fid:
        try:
            if wm_type == "video":
                await bot.send_video(chat_id=chat_id, video=wm_fid, caption=text, reply_markup=markup, parse_mode="HTML")
                return
            if wm_type == "animation":
                await bot.send_animation(chat_id=chat_id, animation=wm_fid, caption=text, reply_markup=markup, parse_mode="HTML")
                return
            if wm_type == "photo":
                await bot.send_photo(chat_id=chat_id, photo=wm_fid, caption=text, reply_markup=markup, parse_mode="HTML")
                return
        except Exception as e:
            logger.warning(f"Welcome media send failed ({wm_type}): {e}")
    if WELCOME_BANNER:
        if os.path.isfile(WELCOME_BANNER):
            with open(WELCOME_BANNER, "rb") as photo:
                await bot.send_photo(chat_id=chat_id, photo=photo, caption=text, reply_markup=markup, parse_mode="HTML")
        else:
            await bot.send_photo(chat_id=chat_id, photo=WELCOME_BANNER, caption=text, reply_markup=markup, parse_mode="HTML")
    else:
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=markup, parse_mode="HTML")

def has_media(message):
    return bool(message and (message.photo or message.video or message.animation or message.document))

def extract_media(message):
    if message.video:
        return "video", message.video.file_id
    if message.animation:
        return "animation", message.animation.file_id
    if message.photo:
        return "photo", message.photo[-1].file_id
    return None, None

def get_device_label(category):
    cat = (category or "").upper().strip()
    if cat == "ANDROID NON ROOT":
        return "Android Non-Root"
    if cat == "ANDROID ROOT":
        return "Android Root"
    if "NON ROOT" in cat or "NONROOT" in cat:
        return "Android Non-Root"
    if "ROOT" in cat:
        return "Android Root"
    if "PC" in cat:
        return "PC"
    if "IOS" in cat:
        return "iOS"
    if "ANDROID" in cat:
        return "Android Mobile"
    return (category or "Android Mobile").title()

def format_display_name(name):
    raw = (name or "").strip()
    if raw and raw == raw.lower():
        return raw.upper()
    return raw

def get_product_caption(category, prod_name):
    device = html.escape(get_device_label(category))
    name = html.escape(format_display_name(prod_name))
    return (
        f'<blockquote>{tg_emoji("product_cart", "🛒")} '
        f'{tg_emoji("arrow", "▶️")} '
        f'<b>{name}</b> '
        f'{tg_emoji("product_cart", "🛒")}</blockquote>\n'
        f'<blockquote>{tg_emoji("crown", "👑")} '
        f'<b>AVAILABLE PLANS AND PRICES</b></blockquote>\n'
        f'<blockquote>{tg_emoji("money_bag", "💰")} '
        f'CHOOSE YOUR ACCESS PLAN:</blockquote>\n'
        f'<blockquote>{tg_emoji("device_phone", "📱")} '
        f'DEVICE: <b>{device}</b></blockquote>'
    )

def is_non_text_message(message):
    return has_media(message) or not getattr(message, "text", None)

def send_rich_message_sync(chat_id, rich_message, reply_markup_dict=None):
    payload = {
        "chat_id": int(chat_id),
        "rich_message": rich_message,
    }
    if reply_markup_dict:
        payload["reply_markup"] = reply_markup_dict
    r = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendRichMessage",
        json=payload,
        timeout=15,
    )
    return r.status_code == 200 and r.json().get("ok", False), r.text

async def show_menu_text(query, context, text, reply_markup, parse_mode="HTML"):
    if is_non_text_message(query.message):
        await query.message.delete()
        await context.bot.send_message(chat_id=query.message.chat_id, text=text, reply_markup=reply_markup, parse_mode=parse_mode)
    else:
        await query.message.edit_text(text=text, reply_markup=reply_markup, parse_mode=parse_mode)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = str(user.id)
    is_new_user = db.get_user(user_id) is None
    db.init_user(user_id, user.username or "User")

    if context.args:
        payload = context.args[0].strip()
        referrer_id = payload.replace("ref_", "").strip()
        logger.info(f"Referral attempt: user={user_id} is_new={is_new_user} payload='{payload}' referrer={referrer_id}")

        if not is_new_user:
            logger.info(f"Referral skipped: {user_id} already existed in DB before this /start (not a new user).")
        elif not referrer_id.isdigit():
            logger.info(f"Referral skipped: payload '{payload}' is not a valid numeric id.")
        else:
            linked = db.set_referrer(user_id, referrer_id)
            if linked:
                logger.info(f"Referral linked: {user_id} -> referred by {referrer_id}")
                try:
                    join_msg = (
                        f"🎉 <b>Naya Referral!</b>\n\n"
                        f"Aapke link se ek naya user join hua hai. "
                        f"Jab wo deposit karega, aapko {REFERRAL_COMMISSION_PERCENT}% bonus milega!"
                    )
                    await context.bot.send_message(chat_id=int(referrer_id), text=join_msg, parse_mode="HTML")
                except Exception as e:
                    logger.warning(f"Could not notify referrer {referrer_id}: {e}")
            else:
                logger.info(f"Referral NOT linked: referrer {referrer_id} not found in DB, or {user_id} already had a referrer.")
    
    if update.message:
        is_admin = is_owner(user.id)
        await send_welcome(context.bot, update.effective_chat.id, user, is_admin=is_admin)

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if not is_owner(user_id):
        await update.message.reply_text("❌ You are not authorized!")
        return
    await update.message.reply_text(
        "🛠 <b>ADMIN PANEL</b>\n\nChoose an action below:",
        reply_markup=get_admin_panel_keyboard(),
        parse_mode="HTML"
    )

async def add_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if not is_owner(user_id):
        await update.message.reply_text("❌ You are not authorized!")
        return

    await update.message.reply_text(
        "➕ <b>ADD PRODUCT (Manual)</b>\n\n"
        "📂 <b>Step 1/4:</b> Category choose karo:",
        reply_markup=get_addproduct_category_keyboard(),
        parse_mode="HTML"
    )

async def verify_qr_payment_after_delay(context: ContextTypes.DEFAULT_TYPE, chat_id, message_id, history_id, delay=20):
    frames = [
        "◐  𝗩𝗘𝗥𝗜𝗙𝗬𝗜𝗡𝗚 𝗬𝗢𝗨𝗥 𝗣𝗔𝗬𝗠𝗘𝗡𝗧.",
        "◓  𝗩𝗘𝗥𝗜𝗙𝗬𝗜𝗡𝗚 𝗬𝗢𝗨𝗥 𝗣𝗔𝗬𝗠𝗘𝗡𝗧..",
        "◑  𝗩𝗘𝗥𝗜𝗙𝗬𝗜𝗡𝗚 𝗬𝗢𝗨𝗥 𝗣𝗔𝗬𝗠𝗘𝗡𝗧...",
        "◒  𝗩𝗘𝗥𝗜𝗙𝗬𝗜𝗡𝗚 𝗬𝗢𝗨𝗥 𝗣𝗔𝗬𝗠𝗘𝗡𝗧..",
    ]
    step = 2.5
    elapsed = 0.0
    i = 1
    while elapsed < delay:
        await asyncio.sleep(step)
        elapsed += step
        row = db.get_history_row(history_id)
        if not row or row[5] not in ("⏳ Pending Payment", "⏳ Waiting Approval", "⏳ Pending Delivery"):
            return
        if elapsed < delay:
            frame = frames[i % len(frames)]
            i += 1
            try:
                await context.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=f'<blockquote><tg-emoji emoji-id="5314413943035278948">⏳</tg-emoji> <b>{frame}</b></blockquote>',
                    parse_mode="HTML"
                )
            except Exception:
                pass

    row = db.get_history_row(history_id)
    if not row:
        return
    if row[5] not in ("⏳ Pending Payment", "⏳ Waiting Approval", "⏳ Pending Delivery"):
        return

    rich_message = {
        "blocks": [
            {"type": "heading", "size": 1, "text": "VERIFICATION FAILED"},
            {"type": "paragraph", "text": f"Order #{history_id} — Try Again"},
        ]
    }
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        pass
    ok, resp_text = await asyncio.to_thread(send_rich_message_sync, chat_id, rich_message, None)
    if not ok:
        logger.warning(f"sendRichMessage verify fail fallback: {resp_text}")
        fail_text = (
            f'<blockquote><b>𝗩𝗘𝗥𝗜𝗙𝗜𝗖𝗔𝗧𝗜𝗢𝗡 𝗙𝗔𝗜𝗟𝗘𝗗</b>\n'
            f'Order #{history_id} — Try Again</blockquote>'
        )
        await context.bot.send_message(
            chat_id=chat_id,
            text=fail_text,
            parse_mode="HTML"
        )

async def check_payment_later(context: ContextTypes.DEFAULT_TYPE, chat_id, message_id, order_id, delay=20):
    await asyncio.sleep(delay)
    order = db.get_order(order_id)
    if not order:
        return
    if order[3] == "completed":
        return

    msg = (
        f'<blockquote><b>𝗩𝗘𝗥𝗜𝗙𝗜𝗖𝗔𝗧𝗜𝗢𝗡 𝗙𝗔𝗜𝗟𝗘𝗗</b>\n'
        f'Order #{order_id} — Try Again</blockquote>'
    )
    try:
        await context.bot.edit_message_caption(
            chat_id=chat_id,
            message_id=message_id,
            caption=msg,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.warning(f"check_payment_later edit failed: {e}")

async def handle_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Wrapper: catches ANY error in button handling and shows it to the user
    directly in Telegram (as a popup alert), instead of failing silently."""
    query = update.callback_query
    try:
        await _handle_callbacks_inner(update, context)
    except Exception as e:
        logger.error(f"handle_callbacks error on data='{query.data}': {e}", exc_info=True)
        # A callback query can only be "answered" once. If _handle_callbacks_inner
        # already called query.answer() before failing later on, this second
        # answer() call itself raises and gets swallowed — meaning the user
        # would see NOTHING at all. So if the alert fails, fall back to a
        # normal chat message, which always works.
        alert_shown = False
        try:
            await query.answer(f"❌ Error: {str(e)[:180]}", show_alert=True)
            alert_shown = True
        except Exception:
            pass
        if not alert_shown:
            try:
                await context.bot.send_message(
                    chat_id=query.message.chat_id,
                    text=f"❌ <b>Error:</b> <code>{str(e)[:300]}</code>",
                    parse_mode="HTML"
                )
            except Exception:
                pass
        if str(update.effective_user.id) == str(ADMIN_ID):
            try:
                await context.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=f"⚠️ <b>Bot Error</b>\n\n🔘 Button: <code>{query.data}</code>\n❌ Error: <code>{str(e)[:500]}</code>",
                    parse_mode="HTML"
                )
            except Exception:
                pass

async def _handle_callbacks_inner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    user_id = str(update.effective_user.id)
    
    await query.answer()
    db.init_user(user_id, update.effective_user.username or "User")
    
    if "kp_amt" not in context.user_data:
        context.user_data["kp_amt"] = ""

    if data == "back_to_menu":
        context.user_data["kp_amt"] = ""
        is_admin = is_owner(user_id)
        if has_welcome_media() or is_non_text_message(query.message):
            await query.message.delete()
            await send_welcome(context.bot, query.message.chat_id, update.effective_user, is_admin=is_admin)
        else:
            welcome_text = get_welcome_text(update.effective_user)
            await query.message.edit_text(text=welcome_text, reply_markup=get_main_menu_keyboard(is_admin=is_admin), parse_mode="HTML")

    elif data == "menu_shop":
        products = db.get_products()
        text = (
            f'<blockquote>{tg_emoji("shop_bag", "🛍")} '
            f'<b>PRODUCT STORE</b> — SHOP '
            f'{tg_emoji("shop_bag", "🛍")}</blockquote>\n'
            f'{tg_emoji("device_phone", "📱")} SELECT YOUR DEVICE TYPE:'
        )
        keyboard = []
        
        for cat in products.keys():
            cb = encode_cb("cat", cat)
            dev_icon = get_device_btn_emoji(cat)
            if dev_icon:
                keyboard.append([CB(f"{cat}", style="primary", icon=dev_icon, callback_data=cb)])
            else:
                cu = (cat or "").upper()
                prefix = "⚡ " if ("ROOT" in cu and "NON" not in cu) else ("💻 " if "PC" in cu else ("🍎 " if "IOS" in cu else "📱 "))
                keyboard.append([CB(f"{prefix}{cat}", style="primary", callback_data=cb)])
        
        keyboard.append([make_back_btn("BACK", "back_to_menu")])
        await show_menu_text(query, context, text, InlineKeyboardMarkup(keyboard))

    elif data.startswith("cat" + SEP):
        parts = decode_cb(data)
        category = parts[1]
        products = db.get_products()
        cat_products = products.get(category, {})
        cat_title = html.escape(category.upper())

        header = (
            f'<blockquote>{tg_emoji("shop_bag", "🛍")} '
            f'<b>PRODUCT STORE</b> — {cat_title} '
            f'{tg_emoji("shop_bag", "🛍")}</blockquote>\n'
            f'{tg_emoji("device_phone", "📱")} SELECT A PRODUCT:'
        )

        keyboard = []
        for prod_name, prod_data in cat_products.items():
            disp_name = format_display_name(prod_name)
            cb = encode_cb("prod", category, prod_name)
            item_icon = get_item_emoji(category, prod_name)
            keyboard.append([CB(f"{disp_name}", style="primary", icon=item_icon, callback_data=cb)])

        if cat_products:
            text = (
                header
                + f'\n\n{tg_emoji("pin", "📌")} '
                + '<b>TAP A PRODUCT TO SEE ITS PLANS AND PRICES</b>'
            )
        else:
            text = header + "\n\n<i>Is category mein abhi koi product nahi hai.</i>"

        keyboard.append([make_back_btn("BACK", "menu_shop")])
        await show_menu_text(query, context, text, InlineKeyboardMarkup(keyboard))

    elif data.startswith("prod" + SEP):
        parts = decode_cb(data)
        category = parts[1]
        prod_name = parts[2]
        products = db.get_products()
        plans = products[category][prod_name]["plans"]
        plan_ids = products[category][prod_name]["plan_ids"]

        text = get_product_caption(category, prod_name)
        keyboard = []
        for plan_name, price in plans.items():
            price_str = f"{price:.0f}" if float(price).is_integer() else f"{price:.2f}"
            label = f"{plan_name} — ₹{price_str}"
            cb = encode_cb("buy", plan_ids[plan_name])
            keyboard.append([CB(label, style="success", icon=get_button_emoji("plan"), callback_data=cb)])
        keyboard.append([CB("BACK", style="danger", icon=get_button_emoji("back"), callback_data=encode_cb("cat", category))])
        markup = InlineKeyboardMarkup(keyboard)

        media = db.get_product_media(category, prod_name)
        if media:
            media_type, file_id = media
            try:
                await query.message.delete()
            except Exception:
                pass
            if media_type == "video":
                await context.bot.send_video(chat_id=query.message.chat_id, video=file_id, caption=text, reply_markup=markup, parse_mode="HTML")
            elif media_type == "animation":
                await context.bot.send_animation(chat_id=query.message.chat_id, animation=file_id, caption=text, reply_markup=markup, parse_mode="HTML")
            elif media_type == "photo":
                await context.bot.send_photo(chat_id=query.message.chat_id, photo=file_id, caption=text, reply_markup=markup, parse_mode="HTML")
            else:
                await context.bot.send_message(chat_id=query.message.chat_id, text=text, reply_markup=markup, parse_mode="HTML")
        else:
            await show_menu_text(query, context, text, markup)

    elif data.startswith("buy" + SEP):
        parts = decode_cb(data)
        plan_row_id = parts[1]

        plan_info = db.get_plan_by_id(plan_row_id)
        if not plan_info:
            await query.answer("❌ Ye product/plan ab available nahi hai.", show_alert=True)
            return

        category = plan_info["category"]
        prod_name = plan_info["name"]
        plan_name = plan_info["plan"]
        price = plan_info["price"]
        active_upi = get_active_upi()

        if not active_upi:
            await query.answer("❌ UPI ID set nahi hai! Admin se contact karein.", show_alert=True)
            return

        disp_name = format_display_name(prod_name)
        device_lbl = get_device_label(category)
        history_id = db.add_history(user_id, prod_name, plan_name, price, "⏳ Pending Payment")
        ref_code = f"ORD{history_id}"

        try:
            qr_img, amt_str = generate_exact_upi_qr(active_upi, price, ref_code)
        except Exception as e:
            logger.error(f"QR generation failed: {e}")
            await query.answer(f"❌ QR error: {e}", show_alert=True)
            return

        context.user_data["pending_proof_order_id"] = history_id
        caption_text = (
            f'<blockquote><tg-emoji emoji-id="6129488844782836766">💸</tg-emoji> <b>PAYMENT</b>  •  <code>#{history_id}</code></blockquote>\n\n'
            f'<blockquote>'
            f'<tg-emoji emoji-id="6129769198773083022">🎩</tg-emoji> <b>{html.escape(disp_name)}</b> ({html.escape(plan_name)})\n\n'
            f'<tg-emoji emoji-id="6129488844782836766">💸</tg-emoji> <b>Amount:</b> ₹{amt_str}\n\n'
            f'<tg-emoji emoji-id="6131886699254388574">📌</tg-emoji> <b>UPI:</b> <code>{html.escape(active_upi)}</code>\n\n'
            f'<tg-emoji emoji-id="6129572317472233948">😎</tg-emoji> <b>Name:</b> Dushyant Store'
            f'</blockquote>\n\n'
            f'Pay exact <b>₹{amt_str}</b> &amp; send screenshot here.'
        )
        verify_icon = get_button_emoji("confirm")
        verify_btn = (
            CB("Verify Payment", style="success", icon=verify_icon, callback_data=encode_cb("paid", history_id))
            if verify_icon else
            CB("Verify Payment", style="success", callback_data=encode_cb("paid", history_id))
        )
        keyboard = [
            [verify_btn],
            [make_back_btn("BACK", encode_cb("prod", category, prod_name))]
        ]
        try:
            await query.message.delete()
        except Exception:
            pass
        await context.bot.send_photo(
            chat_id=query.message.chat_id,
            photo=qr_img,
            caption=caption_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )

    elif data.startswith("paid" + SEP):
        history_id = int(decode_cb(data)[1])
        row = db.get_history_row(history_id)
        if not row:
            await query.answer("❌ Order nahi mila.", show_alert=True)
            return
        _, order_uid, prod_name, plan_name, price, current_key, _ = row
        if current_key not in ("⏳ Pending Payment", "⏳ Waiting Approval", "⏳ Pending Delivery"):
            await query.answer("✅ Ye order pehle hi process ho chuka hai!", show_alert=True)
            return

        already_notified = (current_key == "⏳ Waiting Approval")
        db.update_history_key(history_id, "⏳ Waiting Approval")
        uname = update.effective_user.username or "User"
        disp_name = format_display_name(prod_name)
        amt_str = f"{float(price):.0f}" if float(price).is_integer() else f"{float(price):.2f}"

        if not already_notified:
            owner_kb = InlineKeyboardMarkup([
                [CB("🔑 Send Key", style="success", callback_data=encode_cb("admin_sendkey", history_id)),
                 CB("❌ Reject", style="danger", callback_data=encode_cb("admin_reject", history_id))]
            ])
            for oid in get_owner_ids():
                try:
                    await context.bot.send_message(
                        chat_id=int(oid),
                        text=(
                            f"💳 <b>NEW QR PAYMENT! (#{history_id})</b>\n"
                            f"━━━━━━━━━━━━━━━━━━\n"
                            f"👤 <b>User:</b> @{html.escape(uname)} (<code>{order_uid}</code>)\n"
                            f"📦 <b>Product:</b> {html.escape(disp_name)}\n"
                            f"⏳ <b>Plan:</b> {html.escape(str(plan_name))}\n"
                            f"💰 <b>Amount:</b> ₹{amt_str}\n\n"
                            f"Payment check karke key bhejein ya reject karein:"
                        ),
                        reply_markup=owner_kb,
                        parse_mode="HTML"
                    )
                except Exception as e:
                    logger.warning(f"Could not notify owner {oid} of payment #{history_id}: {e}")

        checking_text = (
            f'<blockquote><tg-emoji emoji-id="5314413943035278948">⏳</tg-emoji> '
            f'<b>◐  𝗩𝗘𝗥𝗜𝗙𝗬𝗜𝗡𝗚 𝗬𝗢𝗨𝗥 𝗣𝗔𝗬𝗠𝗘𝗡𝗧.</b></blockquote>'
        )
        try:
            await query.message.delete()
        except Exception:
            pass
        sent_msg = await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=checking_text,
            parse_mode="HTML"
        )
        asyncio.create_task(
            verify_qr_payment_after_delay(context, sent_msg.chat_id, sent_msg.message_id, history_id, delay=20)
        )

    elif data == "menu_profile":
        balance = db.get_balance(user_id)
        bal_str = f"{balance:.0f}" if float(balance).is_integer() else f"{balance:.2f}"
        order_count = db.get_order_count(user_id)
        raw_name = update.effective_user.first_name or update.effective_user.username or "User"
        first_name = html.escape(raw_name)

        keyboard = [
            [CB("Buy Now", style="success", callback_data="menu_shop")],
            [make_link_button("Pay Proof", "primary", "pay_proof_link", "menu_pay_proof"),
             make_link_button("Support", "primary", "support_link", "menu_support", default_val="@Karan")],
            [make_link_button("How to Use", "primary", "how_to_use_link", "menu_tutorial")],
            [make_back_btn("Back to Menu", "back_to_menu")]
        ]
        markup = InlineKeyboardMarkup(keyboard)
        rich_message = {
            "blocks": [
                {
                    "type": "heading",
                    "size": 1,
                    "text": ["👤 ", "PROFILE"]
                },
                {
                    "type": "heading",
                    "size": 3,
                    "text": [rich_emoji("arrow", "▶️"), f" {raw_name}"]
                },
                {
                    "type": "table",
                    "is_bordered": True,
                    "cells": [
                        [
                            {"text": [rich_emoji("arrow", "▶️"), " USER ID"]},
                            {"text": str(user_id)}
                        ],
                        [
                            {"text": [rich_emoji("money_spray", "💸"), " BALANCE"]},
                            {"text": bal_str}
                        ],
                        [
                            {"text": [rich_emoji("pin", "📌"), " ORDERS"]},
                            {"text": str(order_count)}
                        ]
                    ]
                },
                {
                    "type": "paragraph",
                    "text": [rich_emoji("money_spray", "💸"), " ADD MONEY TO YOUR BALANCE AND BUY ANY PANEL"]
                }
            ]
        }

        try:
            await query.message.delete()
        except Exception:
            pass
        ok, resp_text = await asyncio.to_thread(
            send_rich_message_sync,
            query.message.chat_id,
            rich_message,
            markup.to_dict(),
        )
        if not ok:
            logger.warning(f"sendRichMessage failed, falling back: {resp_text}")
            fallback_text = (
                f'👤 <b>PROFILE</b>\n\n'
                f'<tg-emoji emoji-id="6129653943325694007">▶️</tg-emoji> <b>{first_name}</b>\n\n'
                f'<blockquote>'
                f'<tg-emoji emoji-id="6129653943325694007">▶️</tg-emoji> <b>USER ID</b>   <code>{user_id}</code>\n'
                f'──────────────────────\n'
                f'<tg-emoji emoji-id="6129488844782836766">💸</tg-emoji> <b>BALANCE</b>   <b>₹{bal_str}</b>\n'
                f'──────────────────────\n'
                f'<tg-emoji emoji-id="6131886699254388574">📌</tg-emoji> <b>ORDERS</b>    <b>{order_count}</b>'
                f'</blockquote>\n\n'
                f'<tg-emoji emoji-id="6129488844782836766">💸</tg-emoji> '
                f'<b>ADD MONEY TO YOUR BALANCE AND BUY ANY PANEL</b>'
            )
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=fallback_text,
                reply_markup=markup,
                parse_mode="HTML",
            )

    elif data == "menu_history":
        history = db.get_history(user_id, 50)
        hist_icon = rich_emoji("history_icon", "📊")
        pin_icon = rich_emoji("pin", "📌")
        if not history:
            keyboard = [
                [CB("Buy Now", style="success", callback_data="menu_shop")],
                [make_back_btn("Back to Menu", "back_to_menu")]
            ]
            markup = InlineKeyboardMarkup(keyboard)
            rich_message = {
                "blocks": [
                    {"type": "heading", "size": 1, "text": [hist_icon, " MY HISTORY"]},
                    {
                        "type": "table",
                        "is_bordered": True,
                        "cells": [
                            [{"text": [pin_icon, " STATUS"]}, {"text": "No history found!"}],
                            [{"text": [rich_emoji("money_spray", "💸"), " ORDERS"]}, {"text": "0"}],
                        ]
                    },
                    {"type": "paragraph", "text": [rich_emoji("arrow", "▶️"), " Tap Buy Now to place your first order!"]},
                ]
            }
            try:
                await query.message.delete()
            except Exception:
                pass
            ok, resp_text = await asyncio.to_thread(send_rich_message_sync, query.message.chat_id, rich_message, markup.to_dict())
            if not ok:
                logger.warning(f"sendRichMessage history failed: {resp_text}")
                await context.bot.send_message(
                    chat_id=query.message.chat_id,
                    text=f'{tg_emoji("history_icon", "📊")} <b>MY HISTORY</b>\n\nNo history found!',
                    reply_markup=markup,
                    parse_mode="HTML",
                )
        else:
            grouped = {}
            for item in history:
                pname = str(item[2])
                grouped.setdefault(pname, []).append(item)
            prod_list = list(grouped.keys())
            context.user_data["hist_products"] = prod_list
            table_rows = [
                [
                    {"text": [rich_emoji("product_hat", "🎩"), f" {format_display_name(pname)}"]},
                    {"text": f"{len(grouped[pname])} order(s)"}
                ]
                for pname in prod_list
            ]
            keyboard = []
            for i, pname in enumerate(prod_list):
                count = len(grouped[pname])
                label = f"{format_display_name(pname)} ({count})"
                keyboard.append([CB(label, style="primary", icon=get_product_emoji("product_hat"), callback_data=encode_cb("hist_prod", i))])
            keyboard.append([make_back_btn("Back to Menu", "back_to_menu")])
            markup = InlineKeyboardMarkup(keyboard)
            rich_message = {
                "blocks": [
                    {"type": "heading", "size": 1, "text": [hist_icon, " MY HISTORY"]},
                    {"type": "heading", "size": 3, "text": [pin_icon, " SELECT A PRODUCT TO VIEW YOUR ORDERS:"]},
                    {"type": "table", "is_bordered": True, "cells": table_rows},
                ]
            }
            try:
                await query.message.delete()
            except Exception:
                pass
            ok, resp_text = await asyncio.to_thread(send_rich_message_sync, query.message.chat_id, rich_message, markup.to_dict())
            if not ok:
                logger.warning(f"sendRichMessage history failed: {resp_text}")
                await context.bot.send_message(
                    chat_id=query.message.chat_id,
                    text=f'{tg_emoji("history_icon", "📊")} <b>MY HISTORY</b>\n\nSELECT A PRODUCT TO VIEW YOUR ORDERS:',
                    reply_markup=markup,
                    parse_mode="HTML",
                )

    elif data.startswith("hist_prod" + SEP):
        idx = int(decode_cb(data)[1])
        prod_list = context.user_data.get("hist_products", [])
        if idx >= len(prod_list):
            await query.answer("❌ List purani ho gayi, History dobara kholo.", show_alert=True)
            return
        pname = prod_list[idx]
        disp = format_display_name(pname)
        history = [item for item in db.get_history(user_id, 50) if str(item[2]) == pname]
        keyboard = [[make_back_btn("Back", "menu_history")]]
        markup = InlineKeyboardMarkup(keyboard)
        if not history:
            await show_menu_text(query, context, f'{tg_emoji("history_icon", "📊")} <b>{html.escape(disp)}</b>\n\n<i>No history found!</i>', markup)
            return
        rows = []
        for item in history[:10]:
            rows.append([
                {"text": f"#{item[0]} • {item[3]} • ₹{item[4]}"},
                {"text": {"type": "code", "text": str(item[5])}}
            ])
        rich_message = {
            "blocks": [
                {"type": "heading", "size": 1, "text": [rich_emoji("history_icon", "📊"), f" {disp}"]},
                {"type": "heading", "size": 3, "text": [rich_emoji("pin", "📌"), f" TOTAL ORDERS: {len(history)}"]},
                {"type": "table", "is_bordered": True, "cells": rows},
            ]
        }
        try:
            await query.message.delete()
        except Exception:
            pass
        ok, resp_text = await asyncio.to_thread(send_rich_message_sync, query.message.chat_id, rich_message, markup.to_dict())
        if not ok:
            logger.warning(f"sendRichMessage hist_prod failed: {resp_text}")
            text = f'{tg_emoji("history_icon", "📊")} <b>{html.escape(disp)}</b>\n\n'
            for item in history[:10]:
                text += (
                    f"<blockquote>🆔 <b>Order #{item[0]}</b>\n"
                    f"⏳ {html.escape(str(item[3]))} — ₹{item[4]}\n"
                    f"🔑 <code>{html.escape(str(item[5]))}</code></blockquote>\n"
                )
            await context.bot.send_message(chat_id=query.message.chat_id, text=text, reply_markup=markup, parse_mode="HTML")

    elif data == "menu_deposit_history":
        history = db.get_deposit_history(user_id, 10)
        
        if not history:
            text = f"📭 <b>No deposits yet</b>\n\nUse Add Balance to make a deposit."
        else:
            total_deposits = sum(row[1] for row in history)
            text = f"<tg-emoji emoji-id=\"6071132024620455409\">⭐</tg-emoji> <b>DEPOSIT HISTORY</b>\n\n"
            text += f"📊 <b>Total Deposits:</b> ₹{total_deposits:.2f}\n"
            text += f"📝 <b>Recent {len(history)} transactions:</b>\n\n"
            text += "━" * 30 + "\n"
            
            for row in history:
                order_id = row[0]
                amount = row[1]
                utr = row[2] if row[2] else "-"
                sender = row[3] if row[3] else "-"
                status = row[4] if row[4] else "completed"
                timestamp = row[5] if row[5] else ""
                
                status_icon = "✅" if status == "completed" else "⏳"
                date_str = timestamp[:16] if timestamp else ""
                
                text += f"\n{status_icon} <b>₹{amount:.2f}</b>\n"
                text += f"   🆔 {order_id}\n"
                text += f"   📅 {date_str}\n"
                if status == "completed":
                    text += f"   🔑 UTR: <code>{utr}</code>\n"
                    text += f"   👤 {sender}\n"
            
            text += "\n━" * 30
        
        keyboard = [[CB("Back to Menu", style="primary", icon=get_button_emoji("back"), callback_data="back_to_menu")]]
        await show_menu_text(query, context, text, InlineKeyboardMarkup(keyboard))

    elif data == "menu_add_balance":
        context.user_data["kp_amt"] = ""
        text = f"""
<blockquote><tg-emoji emoji-id="6010080962883361959">⭐</tg-emoji> ENTER CUSTOM AMOUNT</blockquote>

➡️ <b>Amount: ₹0 💵</b>

👑 <b>Use the keypad below to enter amount.</b>
"""
        await show_menu_text(query, context, text, get_numeric_keypad())

    elif data.startswith("kp_"):
        action = data.split("kp_")[1]
        current = context.user_data["kp_amt"]

        if action.isdigit():
            if current == "0": current = ""
            current += action
        elif action == "clear":
            current = ""
        elif action == "confirm":
            if not current or not current.isdigit() or int(current) <= 0:
                await query.answer("❌ Please enter a valid amount!", show_alert=True)
                return
            
            original_amount = int(current)
            if original_amount < MIN_AMOUNT:
                await query.answer(f"❌ Minimum amount is ₹{MIN_AMOUNT}", show_alert=True)
                return
            
            ref_code = generate_ref_code()

            try:
                qr_img, final_amount = generate_upi_qr(get_active_upi(), original_amount, ref_code)
            except Exception as e:
                logger.error(f"QR generation failed: {e}")
                await query.answer(
                    "❌ QR generate nahi ho paaya. Error: " + str(e),
                    show_alert=True
                )
                return

            expiry_time = (datetime.now() + timedelta(minutes=5)).strftime("%d-%m-%Y %H:%M:%S")

            order_id = f"ADD_{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4].upper()}"
            db.create_order(order_id, user_id, final_amount)

            caption_text = (
                f'<blockquote><tg-emoji emoji-id="6129488844782836766">💸</tg-emoji> <b>ADD BALANCE</b></blockquote>\n\n'
                f'<blockquote>'
                f'<tg-emoji emoji-id="6129488844782836766">💸</tg-emoji> <b>Amount:</b> ₹{final_amount:.2f}\n\n'
                f'<tg-emoji emoji-id="6131886699254388574">📌</tg-emoji> <b>UPI:</b> <code>{html.escape(get_active_upi())}</code>\n\n'
                f'<tg-emoji emoji-id="6129572317472233948">😎</tg-emoji> <b>Name:</b> Dushyant Store'
                f'</blockquote>\n\n'
                f'Pay exact <b>₹{final_amount:.2f}</b> to auto-verify.'
            )
            keyboard = [
                [CB("Verify Payment", style="success", icon=get_button_emoji("confirm"), callback_data=f"verify_{order_id}")],
                [CB("Cancel", style="danger", icon=get_button_emoji("cancel"), callback_data="menu_add_balance")]
            ]

            try:
                await context.bot.send_photo(chat_id=query.message.chat_id, photo=qr_img, caption=caption_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
            except Exception as e:
                logger.error(f"Failed to send QR photo: {e}")
                await query.answer("❌ QR bhej nahi paya, dobara try karo.", show_alert=True)
                return

            try:
                await query.message.delete()
            except Exception:
                pass
            return

        context.user_data["kp_amt"] = current
        display_amt = current if current else "0"
        text = f"""
<blockquote><tg-emoji emoji-id="6010080962883361959">⭐</tg-emoji> ENTER CUSTOM AMOUNT</blockquote>

➡️ <b>Amount: ₹{display_amt} 💵</b>

👑 <b>Use the keypad below to enter amount.</b>
"""
        try:
            await query.message.edit_text(text=text, reply_markup=get_numeric_keypad(), parse_mode="HTML")
        except:
            pass

    elif data.startswith("verify_"):
        order_id = data.split("verify_")[1]
        order = db.get_order(order_id)
        
        if not order:
            await query.answer("❌ Order not found!", show_alert=True)
            return
        
        if order[3] == "completed":
            await query.answer("✅ Already verified!", show_alert=True)
            msg = f"✅ <b>Already Verified!</b>\n₹{order[2]} added to your wallet."
            await query.message.edit_caption(caption=msg, parse_mode="HTML")
            return
        
        await query.answer("⏳ Checking payment...")
        msg = f"""
<tg-emoji emoji-id="6070873970100409600">⭐</tg-emoji> <b>PAYMENT VERIFICATION</b>
━━━━━━━━━━━━━━━━━━
🆔 <b>Order:</b> <code>{order_id}</code>
💰 <b>Amount:</b> ₹{order[2]:.2f}
━━━━━━━━━━━━━━━━━━
📱 Please wait 10-15 seconds...
Payment will be auto-detected!
"""
        await query.message.edit_caption(caption=msg, parse_mode="HTML")
        asyncio.create_task(
            check_payment_later(context, query.message.chat_id, query.message.message_id, order_id)
        )

    elif data.startswith("admin_"):
        if not is_owner(user_id):
            await query.answer("❌ You are not authorized!", show_alert=True)
            return

        if data == "admin_panel":
            text = "🛠 <b>ADMIN PANEL</b>\n\nChoose an action below:"
            await show_menu_text(query, context, text, get_admin_panel_keyboard())

        elif data == "admin_owners":
            co = get_co_owners()
            co_lines = "\n".join(f"• <code>{oid}</code>" for oid in co) if co else "<i>Abhi koi co-owner nahi hai.</i>"
            text = (
                "👑 <b>MANAGE OWNERS</b>\n\n"
                f"⭐ <b>Main Owner:</b> <code>{ADMIN_ID}</code>\n\n"
                f"👥 <b>Co-Owners ({len(co)}):</b>\n{co_lines}"
            )
            keyboard = [
                [CB("➕ Make Owner", style="success", callback_data="admin_add_owner"),
                 CB("➖ Remove Owner", style="danger", callback_data="admin_remove_owner")],
                [CB("🔙 Back", style="danger", callback_data="admin_panel")]
            ]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data == "admin_add_owner":
            context.user_data["awaiting_add_owner"] = True
            await query.message.edit_text(
                "👑 <b>MAKE OWNER</b>\n\n"
                "Jis user ko Owner banana hai uski <b>numeric User ID</b> bhejo:\n"
                "Example: <code>1234567890</code>\n\nCancel: /cancel",
                reply_markup=InlineKeyboardMarkup([[CB("🔙 Back", style="danger", callback_data="admin_owners")]]),
                parse_mode="HTML"
            )

        elif data == "admin_remove_owner":
            co = get_co_owners()
            if not co:
                await query.answer("ℹ️ Koi co-owner nahi hai.", show_alert=True)
                return
            context.user_data["awaiting_remove_owner"] = True
            co_lines = "\n".join(f"• <code>{oid}</code>" for oid in co)
            await query.message.edit_text(
                f"➖ <b>REMOVE OWNER</b>\n\nCurrent co-owners:\n{co_lines}\n\n"
                f"Jise hatana hai uski <b>User ID</b> bhejo:\nCancel: /cancel",
                reply_markup=InlineKeyboardMarkup([[CB("🔙 Back", style="danger", callback_data="admin_owners")]]),
                parse_mode="HTML"
            )

        elif data == "admin_welcomemedia":
            wm_type = db.get_setting("welcome_media_type", "")
            status = f"Current: <b>{wm_type.upper()}</b> attached" if wm_type else "Current: Koi photo/video nahi laga"
            context.user_data["awaiting_welcome_media"] = True
            keyboard = []
            if wm_type:
                keyboard.append([CB("🗑 Remove Welcome Media", style="danger", callback_data="admin_del_welcomemedia")])
            keyboard.append([CB("🔙 Back", style="danger", callback_data="admin_panel")])
            await query.message.edit_text(
                f"🖼 <b>WELCOME BANNER MEDIA</b>\n\n"
                f"{status}\n\n"
                f"Ab welcome caption ke upar lagane ke liye ek <b>PHOTO</b>, <b>VIDEO</b>, ya <b>GIF</b> bhejo!\n"
                f"Cancel: /cancel",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data == "admin_del_welcomemedia":
            context.user_data.pop("awaiting_welcome_media", None)
            db.delete_setting("welcome_media_type")
            db.delete_setting("welcome_media_file_id")
            await query.message.edit_text(
                "✅ Welcome banner media hata diya gaya!",
                reply_markup=InlineKeyboardMarkup([[CB("Back to Admin Panel", style="danger", callback_data="admin_panel")]]),
                parse_mode="HTML"
            )

        elif data == "admin_getdata":
            stats = db.get_stats()
            prod_count = len(db.get_all_products_flat())
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            caption = (
                f"💾 <b>BOT DATABASE BACKUP</b>\n\n"
                f"📅 <b>Date:</b> {now_str}\n"
                f"👥 <b>Users:</b> {stats['total_users']}\n"
                f"📦 <b>Products:</b> {prod_count}\n"
                f"🧾 <b>Orders/History:</b> {stats['total_sales']}\n"
                f"👑 <b>Co-Owners:</b> {len(get_co_owners())}\n\n"
                f"<i>Is file ko safe rakho — Render/server reset hone par \"Restore Data\" se sab kuch wapas aa jayega!</i>"
            )
            keyboard = [
                [CB("Upload Data", style="primary", callback_data="admin_restoredata")],
                [CB("Back to Admin Panel", style="danger", callback_data="admin_panel")]
            ]
            if os.path.isfile(DB_FILE):
                with open(DB_FILE, "rb") as f:
                    await context.bot.send_document(
                        chat_id=query.message.chat_id,
                        document=f,
                        filename=f"store_data_backup_{datetime.now().strftime('%Y%m%d_%H%M')}.db",
                        caption=caption,
                        reply_markup=InlineKeyboardMarkup(keyboard),
                        parse_mode="HTML"
                    )
            else:
                await query.answer("❌ DB file nahi mili!", show_alert=True)

        elif data == "admin_restoredata":
            context.user_data["awaiting_restore_db"] = True
            restore_text = (
                "<b>UPLOAD / RESTORE DATA</b>\n\n"
                "Apni backup <code>.db</code> file yahan <b>Document</b> ke roop mein bhejo!\n\n"
                "Current DB automatically <code>store_data.db.bak</code> mein save rahega.\n"
                "Cancel: /cancel"
            )
            restore_kb = InlineKeyboardMarkup([[CB("Back", style="danger", callback_data="admin_panel")]])
            await show_menu_text(query, context, restore_text, restore_kb)

        elif data == "admin_broadcast":
            context.user_data["awaiting_broadcast"] = True
            text = (
                "📢 <b>Broadcast Mode ON</b>\n\n"
                "Ab jo bhi message bhejoge (text, photo, video, voice, audio, document, sticker — kuch bhi) "
                "wo sabhi users ko bhej diya jaayega.\n\n"
                "Cancel karne ke liye /cancel bhejo."
            )
            keyboard = [[CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data == "admin_addprod_skipvideo":
            cat = context.user_data.pop("new_prod_cat", "ANDROID NON ROOT")
            name = context.user_data.pop("new_prod_name", "")
            plans = context.user_data.pop("new_prod_plans", [])
            context.user_data.pop("awaiting_addprod_video", None)
            if not name or not plans:
                await query.answer("❌ Session expire ho gaya, dobara Add Product karo.", show_alert=True)
                return
            try:
                db.add_product_plans(cat, name, plans)
                plan_lines = "\n".join(
                    f"• {html.escape(p)} — <b>₹{pr:.0f}</b>" if pr.is_integer() else f"• {html.escape(p)} — <b>₹{pr:.2f}</b>"
                    for p, pr in plans
                )
                keyboard = [
                    [CB("➕ Add Another Product", style="success", icon=get_button_emoji("add"), callback_data="admin_addproduct")],
                    [CB("Back to Admin Panel", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]
                ]
                await query.message.edit_text(
                    f"✅ <b>Product Added!</b>\n\n"
                    f"📂 <b>Category:</b> {html.escape(cat)}\n"
                    f"📦 <b>Product:</b> {html.escape(name)}\n\n"
                    f"💰 <b>Price List ({len(plans)} plan):</b>\n{plan_lines}",
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.error(f"add_product DB error: {e}")
                await query.message.edit_text(f"❌ Product save nahi ho paya: {e}")

        elif data == "admin_emojis":
            text = (
                "🎨 <b>EMOJI IDs</b>\n\n"
                "Home / Product / Device / Plan / Verify / Back buttons ke emojis yahan se badlo:"
            )
            keyboard = [
                [CB("Home Buttons", style="primary", callback_data="admin_emojis_home")],
                [CB("Product Buttons", style="primary", callback_data="admin_emojis_items")],
                [CB("Device Buttons", style="primary", callback_data="admin_emojis_devices")],
                [CB("Plan Button", style="success", callback_data="admin_emoji_plan"),
                 CB("Verify Button", style="success", callback_data="admin_emoji_verify")],
                [CB("Back Button", style="danger", callback_data="admin_emoji_back")],
                [CB("Back to Admin", style="danger", callback_data="admin_panel")]
            ]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data == "admin_emojis_home":
            home_buttons = [
                ("shop", "Buy Now"),
                ("order_history", "History"),
                ("profile", "Profile"),
                ("tutorial", "How to Use"),
                ("support", "Support"),
                ("warning", "Admin Panel"),
            ]
            lines = []
            keyboard = []
            row = []
            for key, lbl in home_buttons:
                cur = get_button_emoji(key)
                cur_show = f"<code>{cur}</code>" if cur else "<i>none</i>"
                lines.append(f"• <b>{lbl}:</b> {cur_show}")
                row.append(CB(lbl, style="primary", icon=cur, callback_data=encode_cb("admin_ehome", key)))
                if len(row) == 2:
                    keyboard.append(row)
                    row = []
            if row:
                keyboard.append(row)
            keyboard.append([CB("🔙 Back", style="danger", callback_data="admin_emojis")])
            text = "🏠 <b>HOME BUTTON EMOJIS</b>\n\n" + "\n".join(lines) + "\n\nChange karne ke liye button dabao:"
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data.startswith("admin_ehome" + SEP):
            key = decode_cb(data)[1]
            name_map = {
                "shop": "Buy Now",
                "order_history": "History",
                "profile": "Profile",
                "tutorial": "How to Use",
                "support": "Support",
                "warning": "Admin Panel",
            }
            if key not in name_map:
                await query.answer("❌ Unknown button.", show_alert=True)
                return
            lbl = name_map[key]
            cur = get_button_emoji(key)
            cur_show = f"<code>{cur}</code>" if cur else "<i>none</i>"
            context.user_data["awaiting_setemoji_target"] = ("btn", key, f"Home: {lbl}", "admin_emojis_home")
            keyboard = [
                [CB("🗑 Remove Icon", style="danger", callback_data="admin_eclear_cur"),
                 CB("↩️ Reset Default", style="primary", callback_data="admin_ereset_cur")],
                [CB("🔙 Back", style="primary", callback_data="admin_emojis_home")]
            ]
            await query.message.edit_text(
                f"🎨 <b>HOME BUTTON EMOJI ID</b>\n\n"
                f"🏠 <b>{lbl}</b>\n"
                f"Current ID: {cur_show}\n\n"
                f"Ab nayi emoji ID bhejo (numbers only):\nCancel: /cancel",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data == "admin_emojis_items":
            products = db.get_all_products_flat()
            context.user_data["emoji_items_list"] = products
            if not products:
                await query.message.edit_text(
                    "📦 <b>Koi product nahi hai.</b>",
                    reply_markup=InlineKeyboardMarkup([[CB("🔙 Back", style="danger", callback_data="admin_emojis")]]),
                    parse_mode="HTML"
                )
            else:
                lines = []
                keyboard = []
                for i, (category, name, _) in enumerate(products):
                    cur = get_item_emoji(category, name)
                    cur_show = f"<code>{cur}</code>" if cur else "<i>none</i>"
                    disp = format_display_name(name)
                    lines.append(f"• <b>{html.escape(disp)}</b> ({html.escape(category)}): {cur_show}")
                    keyboard.append([CB(f"{disp} ({category})", style="primary", icon=cur, callback_data=encode_cb("admin_eitem", i))])
                keyboard.append([CB("🔙 Back", style="danger", callback_data="admin_emojis")])
                text = "📦 <b>PRODUCT BUTTON EMOJIS</b>\n\n" + "\n".join(lines) + "\n\nChange karne ke liye product dabao:"
                await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data.startswith("admin_eitem" + SEP):
            idx = int(decode_cb(data)[1])
            products = context.user_data.get("emoji_items_list", [])
            if idx >= len(products):
                await query.answer("❌ List purani ho gayi, dobara kholo.", show_alert=True)
                return
            category, name, _ = products[idx]
            disp = format_display_name(name)
            key = f"{category.strip()}::{name.strip()}"
            cur = get_item_emoji(category, name)
            cur_show = f"<code>{cur}</code>" if cur else "<i>none</i>"
            context.user_data["awaiting_setemoji_target"] = ("item", key, f"{disp} ({category})", "admin_emojis_items")
            keyboard = [
                [CB("🗑 Remove Icon", style="danger", callback_data="admin_eclear_cur"),
                 CB("↩️ Reset Default", style="primary", callback_data="admin_ereset_cur")],
                [CB("🔙 Back", style="primary", callback_data="admin_emojis_items")]
            ]
            await query.message.edit_text(
                f"🎨 <b>PRODUCT EMOJI ID</b>\n\n"
                f"📦 <b>{html.escape(disp)}</b> ({html.escape(category)})\n"
                f"Current ID: {cur_show}\n\n"
                f"Ab nayi emoji ID bhejo (numbers only):\nCancel: /cancel",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data == "admin_emojis_devices":
            cats = list(dict.fromkeys(["ANDROID NON ROOT", "ANDROID ROOT", "PC", "IOS"] + db.get_categories()))
            context.user_data["emoji_devs_list"] = cats
            lines = []
            keyboard = []
            for i, cat in enumerate(cats):
                cur = get_device_btn_emoji(cat)
                cur_show = f"<code>{cur}</code>" if cur else "<i>none</i>"
                lines.append(f"• <b>{html.escape(cat)}</b>: {cur_show}")
                keyboard.append([CB(cat, style="primary", icon=cur, callback_data=encode_cb("admin_edev", i))])
            keyboard.append([CB("🔙 Back", style="danger", callback_data="admin_emojis")])
            text = "📱 <b>DEVICE BUTTON EMOJIS</b>\n\n" + "\n".join(lines) + "\n\nChange karne ke liye device dabao:"
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data.startswith("admin_edev" + SEP):
            idx = int(decode_cb(data)[1])
            cats = context.user_data.get("emoji_devs_list", [])
            if idx >= len(cats):
                await query.answer("❌ List purani ho gayi, dobara kholo.", show_alert=True)
                return
            cat = cats[idx]
            cur = get_device_btn_emoji(cat)
            cur_show = f"<code>{cur}</code>" if cur else "<i>none</i>"
            context.user_data["awaiting_setemoji_target"] = ("dev", cat.upper().strip(), cat, "admin_emojis_devices")
            keyboard = [
                [CB("🗑 Remove Icon", style="danger", callback_data="admin_eclear_cur"),
                 CB("↩️ Reset Default", style="primary", callback_data="admin_ereset_cur")],
                [CB("🔙 Back", style="primary", callback_data="admin_emojis_devices")]
            ]
            await query.message.edit_text(
                f"🎨 <b>DEVICE EMOJI ID</b>\n\n"
                f"📱 <b>{html.escape(cat)}</b>\n"
                f"Current ID: {cur_show}\n\n"
                f"Ab nayi emoji ID bhejo (numbers only):\nCancel: /cancel",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data in ["admin_emoji_plan", "admin_emoji_back", "admin_emoji_verify"]:
            key_map = {
                "admin_emoji_plan": ("plan", "Plan Button"),
                "admin_emoji_back": ("back", "Back Button"),
                "admin_emoji_verify": ("confirm", "Verify Payment Button"),
            }
            key, lbl = key_map[data]
            cur = get_button_emoji(key)
            cur_show = f"<code>{cur}</code>" if cur else "<i>none</i>"
            context.user_data["awaiting_setemoji_target"] = ("btn", key, lbl, "admin_emojis")
            keyboard = [
                [CB("Remove Icon", style="danger", callback_data="admin_eclear_cur"),
                 CB("Reset Default", style="primary", callback_data="admin_ereset_cur")],
                [CB("Back", style="primary", callback_data="admin_emojis")]
            ]
            await query.message.edit_text(
                f"🎨 <b>{lbl.upper()} EMOJI ID</b>\n\n"
                f"Current ID: {cur_show}\n\n"
                f"Ab nayi emoji ID bhejo (numbers only):\nCancel: /cancel",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data in ["admin_eclear_cur", "admin_ereset_cur"]:
            target = context.user_data.pop("awaiting_setemoji_target", None)
            if not target:
                await query.answer("❌ Session expire ho gaya, dobara kholo.", show_alert=True)
                return
            group, key, label_txt, back_cb = target
            if data == "admin_eclear_cur":
                db.set_setting(f"emoji_{group}_{key}", "__NONE__")
                msg = f"✅ <b>{html.escape(label_txt)}</b> ka emoji icon hata diya gaya!"
            else:
                db.delete_setting(f"emoji_{group}_{key}")
                msg = f"✅ <b>{html.escape(label_txt)}</b> default par reset ho gaya!"
            await query.message.edit_text(
                msg,
                reply_markup=InlineKeyboardMarkup([[CB("🔙 Back", style="primary", callback_data=back_cb)]]),
                parse_mode="HTML"
            )

        elif data == "admin_changeupi":
            cur = get_active_upi() or "Not set"
            context.user_data["awaiting_change_upi"] = True
            keyboard = [
                [CB("↩️ Reset Default", style="primary", callback_data="admin_resetupi")],
                [CB("🔙 Back", style="danger", callback_data="admin_panel")]
            ]
            await query.message.edit_text(
                f"💳 <b>CHANGE UPI ID</b>\n\n"
                f"Current UPI: <code>{html.escape(cur)}</code>\n\n"
                f"Ab nayi UPI ID bhejo (isi se saare QR banenge):\n"
                f"Example: <code>name@ybl</code> ya <code>name@fam</code>\n\n"
                f"Cancel: /cancel",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data == "admin_resetupi":
            context.user_data.pop("awaiting_change_upi", None)
            db.delete_setting("upi_id")
            await query.message.edit_text(
                f"✅ UPI ID default (<code>{html.escape(RECEIVER_UPI)}</code>) par reset ho gayi!",
                reply_markup=InlineKeyboardMarkup([[CB("Back to Admin Panel", style="danger", callback_data="admin_panel")]]),
                parse_mode="HTML"
            )

        elif data.startswith("admin_reject" + SEP):
            history_id = int(decode_cb(data)[1])
            row = db.get_history_row(history_id)
            if not row:
                await query.answer("❌ Order nahi mila.", show_alert=True)
                return
            _, target_uid, prod_name, plan_name, price, current_key, _ = row
            if current_key == "❌ Rejected":
                await query.answer("⚠️ Already rejected!", show_alert=True)
                return
            db.update_history_key(history_id, "❌ Rejected")
            try:
                await context.bot.send_message(
                    chat_id=int(target_uid),
                    text=(
                        f"❌ <b>PAYMENT REJECTED</b>\n\n"
                        f"🆔 Order: #{history_id}\n"
                        f"📦 {html.escape(str(prod_name))} ({html.escape(str(plan_name))})\n"
                        f"💰 ₹{price}\n\n"
                        f"Agar aapne payment kiya tha to Support par screenshot bhejein."
                    ),
                    parse_mode="HTML"
                )
            except Exception:
                pass
            await query.message.edit_text(
                f"❌ <b>Order #{history_id} Rejected!</b>\nUser <code>{target_uid}</code> ko notify kar diya gaya.",
                parse_mode="HTML"
            )

        elif data == "admin_changelinks":
            sup = db.get_setting("support_link", "@Karan")
            proof = db.get_setting("pay_proof_link", "Not set")
            htu = db.get_setting("how_to_use_link", "Not set")
            text = (
                "🔗 <b>CHANGE LINKS</b>\n\n"
                f"💬 <b>Support:</b> <code>{html.escape(sup)}</code>\n"
                f"📸 <b>Pay Proof:</b> <code>{html.escape(proof)}</code>\n"
                f"📘 <b>How to Use:</b> <code>{html.escape(htu)}</code>\n\n"
                "Jis link ko badalna hai uspe tap karo:"
            )
            keyboard = [
                [CB("💬 Support Link", style="primary", callback_data=encode_cb("admin_setlink", "support_link"))],
                [CB("📸 Pay Proof Link", style="primary", callback_data=encode_cb("admin_setlink", "pay_proof_link"))],
                [CB("📘 How to Use Link", style="primary", callback_data=encode_cb("admin_setlink", "how_to_use_link"))],
                [CB("🔙 Back", style="danger", callback_data="admin_panel")]
            ]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data.startswith("admin_setlink" + SEP):
            link_key = decode_cb(data)[1]
            labels = {
                "support_link": ("Support Link / @Username", "@Karan ya https://t.me/username"),
                "pay_proof_link": ("Pay Proof Channel Link", "https://t.me/yourproofchannel"),
                "how_to_use_link": ("How to Use Video / Guide Link", "https://t.me/... ya https://youtube.com/..."),
            }
            if link_key not in labels:
                await query.answer("❌ Unknown link.", show_alert=True)
                return
            title, example = labels[link_key]
            cur = db.get_setting(link_key, "Not set")
            context.user_data["awaiting_setlink_key"] = link_key
            keyboard = [
                [CB("🗑 Remove / Reset", style="danger", callback_data=encode_cb("admin_resetlink", link_key))],
                [CB("🔙 Back", style="primary", callback_data="admin_changelinks")]
            ]
            await query.message.edit_text(
                f"🔗 <b>UPDATE {title.upper()}</b>\n\n"
                f"Current: <code>{html.escape(cur)}</code>\n\n"
                f"Ab naya link / username bhejo:\n"
                f"Example: <code>{example}</code>\n\n"
                f"Cancel: /cancel",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data.startswith("admin_resetlink" + SEP):
            link_key = decode_cb(data)[1]
            context.user_data.pop("awaiting_setlink_key", None)
            db.delete_setting(link_key)
            keyboard = [[CB("Back to Change Links", style="primary", callback_data="admin_changelinks")]]
            await query.message.edit_text(
                f"✅ Link reset kar diya gaya!",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data == "admin_setvideo":
            products = db.get_all_products_flat()
            context.user_data["vid_products"] = products
            if not products:
                text = "📦 <b>Koi product nahi hai.</b>"
                keyboard = [[CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]]
                await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
            else:
                text = "🎬 <b>SET PRODUCT VIDEO / PHOTO</b>\n\nJis product ka video lagana / badalna hai use dabao:"
                keyboard = []
                for i, (category, name, plan_count) in enumerate(products):
                    has_vid = "🎬 " if db.get_product_media(category, name) else ""
                    label = f"{has_vid}{name} ({category})"
                    keyboard.append([CB(label, style="primary", callback_data=encode_cb("admin_setvid_select", i))])
                keyboard.append([CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")])
                await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data.startswith("admin_setvid_select" + SEP):
            idx = int(decode_cb(data)[1])
            products = context.user_data.get("vid_products", [])
            if idx >= len(products):
                await query.answer("❌ List purani ho gayi, dobara kholo.", show_alert=True)
                return
            category, name, _ = products[idx]
            context.user_data["awaiting_setvideo_target"] = (category, name)
            existing = db.get_product_media(category, name)
            status_line = f"\nCurrent: <b>{existing[0].upper()}</b> attached" if existing else "\nCurrent: Koi video/photo nahi hai"
            keyboard = []
            if existing:
                keyboard.append([CB("🗑 Remove Video", style="danger", icon=get_button_emoji("remove"), callback_data=encode_cb("admin_setvid_remove", idx))])
            keyboard.append([CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_setvideo")])
            await query.message.edit_text(
                f"🎬 <b>SET MEDIA</b>\n\n"
                f"📦 <b>Product:</b> {html.escape(name)}\n"
                f"📂 <b>Category:</b> {html.escape(category)}{status_line}\n\n"
                f"Ab is product ka <b>VIDEO</b> (ya GIF / photo) bhejo!\n"
                f"Cancel: /cancel",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data.startswith("admin_setvid_remove" + SEP):
            idx = int(decode_cb(data)[1])
            products = context.user_data.get("vid_products", [])
            if idx >= len(products):
                await query.answer("❌ List purani ho gayi, dobara kholo.", show_alert=True)
                return
            category, name, _ = products[idx]
            context.user_data.pop("awaiting_setvideo_target", None)
            db.delete_product_media(category, name)
            keyboard = [[CB("Back to Admin Panel", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]]
            await query.message.edit_text(
                f"✅ <b>Video Removed!</b>\n\n📦 {html.escape(name)} ({html.escape(category)})",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data == "admin_addproduct":
            for k in ["awaiting_addprod_cat", "awaiting_addprod_name", "awaiting_addprod_prices", "awaiting_addprod_video", "new_prod_cat", "new_prod_name", "new_prod_plans"]:
                context.user_data.pop(k, None)
            text = (
                "➕ <b>ADD PRODUCT (Manual)</b>\n\n"
                "📂 <b>Step 1/4:</b> Category choose karo:"
            )
            await query.message.edit_text(text=text, reply_markup=get_addproduct_category_keyboard(), parse_mode="HTML")

        elif data.startswith("admin_addprod_cat" + SEP):
            cat = decode_cb(data)[1]
            context.user_data["new_prod_cat"] = cat
            context.user_data["awaiting_addprod_name"] = True
            text = (
                f"✅ Category: <b>{html.escape(cat)}</b>\n\n"
                f"📦 <b>Step 2/4:</b> Ab <b>product ka naam</b> likho:\n"
                f"Example: <code>BALA MOD FF</code>\n\n"
                f"Cancel karne ke liye /cancel bhejo."
            )
            keyboard = [[CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_addproduct")]]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data == "admin_addprod_newcat":
            context.user_data["awaiting_addprod_cat"] = True
            text = (
                "➕ <b>NEW CATEGORY</b>\n\n"
                "Nayi category ka naam likho (e.g. <code>BGMI</code> ya <code>EMULATOR</code>):\n\n"
                "Cancel karne ke liye /cancel bhejo."
            )
            keyboard = [[CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_addproduct")]]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data.startswith("admin_sendkey" + SEP):
            history_id = int(decode_cb(data)[1])
            row = db.get_history_row(history_id)
            if not row:
                await query.answer("❌ Order nahi mila.", show_alert=True)
                return
            context.user_data["awaiting_sendkey_id"] = history_id
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    f"🔑 <b>Order #{history_id}</b> ({html.escape(str(row[2]))} - {html.escape(str(row[3]))})\n\n"
                    f"Ab user <code>{row[1]}</code> ke liye <b>key bhejo</b>:\n"
                    f"Cancel karne ke liye /cancel bhejo."
                ),
                parse_mode="HTML"
            )

        elif data.startswith("admin_refund" + SEP):
            history_id = int(decode_cb(data)[1])
            row = db.get_history_row(history_id)
            if not row:
                await query.answer("❌ Order nahi mila.", show_alert=True)
                return
            _, target_uid, prod_name, plan_name, price, current_key, _ = row
            if current_key == "❌ Refunded":
                await query.answer("⚠️ Already refunded!", show_alert=True)
                return
            db.update_balance(target_uid, price)
            db.update_history_key(history_id, "❌ Refunded")
            try:
                await context.bot.send_message(
                    chat_id=int(target_uid),
                    text=(
                        f"↩️ <b>ORDER REFUNDED</b>\n\n"
                        f"🆔 Order: #{history_id}\n"
                        f"📦 {html.escape(str(prod_name))} ({html.escape(str(plan_name))})\n"
                        f"💰 <b>₹{price}</b> aapke wallet mein refund ho gaye!"
                    ),
                    parse_mode="HTML"
                )
            except Exception:
                pass
            await query.message.edit_text(
                f"↩️ <b>Order #{history_id} Refunded!</b>\n\n"
                f"₹{price} user <code>{target_uid}</code> ko wapas mil gaye.",
                parse_mode="HTML"
            )

        elif data == "admin_removecategory":
            cats = db.get_categories()
            context.user_data["rm_categories"] = cats
            if not cats:
                await query.message.edit_text(
                    "<b>Koi category nahi hai.</b>",
                    reply_markup=InlineKeyboardMarkup([[CB("Back", style="danger", callback_data="admin_panel")]]),
                    parse_mode="HTML"
                )
            else:
                all_prods = db.get_all_products_flat()
                counts = {}
                for c_name, _, _ in all_prods:
                    counts[c_name] = counts.get(c_name, 0) + 1
                keyboard = [
                    [CB(f"{cat} ({counts.get(cat, 0)} products)", style="danger", callback_data=encode_cb("admin_rmcat_select", i))]
                    for i, cat in enumerate(cats)
                ]
                keyboard.append([CB("Back", style="primary", callback_data="admin_panel")])
                await query.message.edit_text(
                    "<b>REMOVE CATEGORY</b>\n\nJis category ko delete karna hai use select karo:",
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode="HTML"
                )

        elif data.startswith("admin_rmcat_select" + SEP):
            idx = int(decode_cb(data)[1])
            cats = context.user_data.get("rm_categories", [])
            if idx >= len(cats):
                await query.answer("List purani ho gayi, dobara kholo.", show_alert=True)
                return
            cat = cats[idx]
            keyboard = [
                [CB("Yes, Delete", style="danger", callback_data=encode_cb("admin_rmcat_confirm", idx)),
                 CB("Cancel", style="primary", callback_data="admin_removecategory")]
            ]
            await query.message.edit_text(
                f"<b>CONFIRM DELETE CATEGORY</b>\n\n"
                f"Category: <b>{html.escape(cat)}</b>\n\n"
                f"Is category ke saare products, plans, aur videos permanently delete ho jayenge. Pakka?",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

        elif data.startswith("admin_rmcat_confirm" + SEP):
            idx = int(decode_cb(data)[1])
            cats = context.user_data.get("rm_categories", [])
            if idx >= len(cats):
                await query.answer("List purani ho gayi, dobara kholo.", show_alert=True)
                return
            cat = cats[idx]
            deleted = db.delete_category(cat)
            await query.message.edit_text(
                f"<b>Category Deleted!</b>\n\n"
                f"Category: <b>{html.escape(cat)}</b> ({deleted} plan(s) removed)",
                reply_markup=InlineKeyboardMarkup([[CB("Back to Admin Panel", style="danger", callback_data="admin_panel")]]),
                parse_mode="HTML"
            )

        elif data == "admin_removeproduct":
            products = db.get_all_products_flat()
            context.user_data["rm_products"] = products
            if not products:
                text = "📦 <b>Koi product nahi hai.</b>"
                keyboard = [[CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]]
                await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
            else:
                text = "🗑 <b>REMOVE PRODUCT</b>\n\nJis product ko delete karna hai use dabao:"
                keyboard = []
                for i, (category, name, plan_count) in enumerate(products):
                    label = f"{name} ({category}) — {plan_count} plan(s)"
                    cb = encode_cb("admin_rmprod_select", i)
                    keyboard.append([CB(label, style="danger", icon=get_button_emoji("remove"), callback_data=cb)])
                keyboard.append([CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")])
                await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data.startswith("admin_rmprod_select" + SEP):
            parts = decode_cb(data)
            idx = int(parts[1])
            products = context.user_data.get("rm_products", [])
            if idx >= len(products):
                await query.answer("❌ List purani ho gayi, dobara kholo.", show_alert=True)
                return
            category, name, plan_count = products[idx]
            text = (
                f"⚠️ <b>Confirm Delete</b>\n\n"
                f"📦 <b>Product:</b> {name}\n"
                f"📂 <b>Category:</b> {category}\n"
                f"⏳ <b>Plans:</b> {plan_count}\n\n"
                f"Yeh product aur iske saare plans permanently delete ho jaayenge. Pakka?"
            )
            keyboard = [
                [CB("Yes, Delete", style="danger", icon=get_button_emoji("confirm"), callback_data=encode_cb("admin_rmprod_confirm", idx)),
                 CB("Cancel", style="primary", icon=get_button_emoji("cancel"), callback_data="admin_removeproduct")]
            ]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data.startswith("admin_rmprod_confirm" + SEP):
            parts = decode_cb(data)
            idx = int(parts[1])
            products = context.user_data.get("rm_products", [])
            if idx >= len(products):
                await query.answer("❌ List purani ho gayi, dobara kholo.", show_alert=True)
                return
            category, name, plan_count = products[idx]
            deleted = db.delete_product(category, name)
            if deleted:
                text = f"✅ <b>Deleted!</b>\n\n📦 {name} ({category}) ke {deleted} plan(s) remove ho gaye."
            else:
                text = "❌ Product nahi mila (shayad pehle hi delete ho chuka hai)."
            keyboard = [[CB("Back to Admin Panel", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data == "admin_stats":
            stats = db.get_stats()
            text = f"""
📊 <b>BOT STATISTICS</b>
━━━━━━━━━━━━━━━━━━
👥 <b>Total Users:</b> {stats['total_users']}
💰 <b>Total Wallet Balance:</b> ₹{stats['total_wallet_balance']:.2f}

📦 <b>Total Orders:</b> {stats['total_orders']}
⏳ <b>Pending Orders:</b> {stats['pending_orders']}
💵 <b>Total Deposited:</b> ₹{stats['total_deposited']:.2f}

🛒 <b>Total Sales:</b> {stats['total_sales']}
📈 <b>Total Sales Value:</b> ₹{stats['total_sales_value']:.2f}
"""
            keyboard = [[CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

        elif data == "admin_users":
            users = db.get_recent_users(20)
            if not users:
                text = "👥 <b>No users yet.</b>"
            else:
                text = "👥 <b>RECENT USERS</b> (latest 20)\n\n"
                for uid, uname, bal in users:
                    text += f"🆔 <code>{uid}</code> — @{uname or 'User'} — ₹{bal:.2f}\n"
            keyboard = [[CB("Back", style="danger", icon=get_button_emoji("back"), callback_data="admin_panel")]]
            await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

    elif data == "menu_referral":
        bot_username = context.bot.username
        ref_link = f"https://t.me/{bot_username}?start=ref_{user_id}"
        stats = db.get_referral_stats(user_id)
        text = f"""
<tg-emoji emoji-id="6071009124131280604">⭐</tg-emoji> <b>REFERRAL PROGRAM</b>

Apna link share karo — jab bhi koi naya user is link se aakar deposit karega, tumhe uske deposit ka <b>{REFERRAL_COMMISSION_PERCENT}% profit</b> turant wallet mein milega!

🔗 <b>Your Referral Link:</b>
<code>{ref_link}</code>

👥 <b>Total Referred Users:</b> {stats['total_referred']}
💰 <b>Total Earned:</b> ₹{stats['total_earned']:.2f}
"""
        keyboard = [[CB("Back", style="primary", icon=get_button_emoji("back"), callback_data="back_to_menu")]]
        await show_menu_text(query, context, text, InlineKeyboardMarkup(keyboard))

    elif data in ["menu_tutorial", "menu_tutorial_hi"]:
        is_hi = (data == "menu_tutorial_hi")
        upi_val = get_active_upi() or "NOT SET"
        support_handle = db.get_setting("support_link", "@Karan").strip() or "@Karan"
        how_to_use_link = db.get_setting("how_to_use_link", "").strip()
        pin = rich_emoji("pin", "📌")

        if is_hi:
            title_text = "HOW TO BUY (हिन्दी)"
            step_title = "STEP BY STEP"
            steps = [
                "BUY NOW बटन दबाएँ",
                "अपना डिवाइस चुनें",
                "जो पैनल चाहिए उस पर टैप करें",
                "दिन चुनें, जैसे 7 DAYS या 10 DAYS",
                "UPI से या QR स्कैन करके पेमेंट करें",
                "पेमेंट का स्क्रीनशॉट भेजें",
                "एडमिन अप्रूवल के बाद आपका पैनल मिल जाएगा",
            ]
            lbl_upi = "UPI"
            lbl_time = "अप्रूवल टाइम"
            val_time = "1-10 मिनट"
            lbl_proof = "प्रूफ चैनल"
            val_proof = "नीचे लिंक देखें"
            warn_text = "सही (exact) अमाउंट ही पे करें, वरना प्रूफ रिजेक्ट हो जाएगा।"
            help_prefix = "किसी भी मदद के लिए: "
            toggle_btn = CB("Translate in English", style="primary", callback_data="menu_tutorial")
        else:
            title_text = "HOW TO BUY"
            step_title = "STEP BY STEP"
            steps = [
                "TAP BUY NOW",
                "CHOOSE YOUR DEVICE",
                "TAP THE PANEL YOU WANT",
                "CHOOSE THE DAYS, LIKE 7 DAYS OR 10 DAYS",
                "PAY BY UPI OR SCAN THE QR",
                "SEND THE PAYMENT SCREENSHOT",
                "GET YOUR PANEL AFTER ADMIN APPROVAL",
            ]
            lbl_upi = "UPI"
            lbl_time = "APPROVAL TIME"
            val_time = "1-10 MINUTES"
            lbl_proof = "PROOF CHANNEL"
            val_proof = "LINK BELOW"
            warn_text = "PAY THE EXACT AMOUNT, OR THE PROOF WILL BE REJECTED."
            help_prefix = "ANY HELP: "
            toggle_btn = CB("Translate in Hindi", style="primary", callback_data="menu_tutorial_hi")

        keyboard = [
            [CB("Buy Now", style="success", callback_data="menu_shop")],
            [make_link_button("Pay Proof", "primary", "pay_proof_link", "menu_pay_proof"),
             make_link_button("Support", "primary", "support_link", "menu_support", default_val="@Karan")],
        ]
        if how_to_use_link and resolve_url(how_to_use_link):
            keyboard.append([CB("Open Guide / Video", style="primary", url=resolve_url(how_to_use_link))])
        keyboard.append([toggle_btn])
        keyboard.append([make_back_btn("Back to Menu", "back_to_menu")])
        markup = InlineKeyboardMarkup(keyboard)

        rich_message = {
            "blocks": [
                {"type": "heading", "size": 1, "text": [pin, f" {title_text}"]},
                {"type": "heading", "size": 2, "text": ["📊 ", step_title]},
                {"type": "list", "is_ordered": True, "items": [{"text": s} for s in steps]},
                {
                    "type": "table",
                    "is_bordered": True,
                    "cells": [
                        [
                            {"text": [pin, f" {lbl_upi}"]},
                            {"text": {"type": "code", "text": upi_val}}
                        ],
                        [
                            {"text": f"⏱ {lbl_time}"},
                            {"text": val_time}
                        ],
                        [
                            {"text": [pin, f" {lbl_proof}"]},
                            {"text": val_proof}
                        ]
                    ]
                },
                {"type": "paragraph", "text": f"⚠️ {warn_text}"},
                {"type": "paragraph", "text": [pin, f" {help_prefix}{support_handle}"]},
            ]
        }

        try:
            await query.message.delete()
        except Exception:
            pass
        ok, resp_text = await asyncio.to_thread(
            send_rich_message_sync,
            query.message.chat_id,
            rich_message,
            markup.to_dict(),
        )
        if not ok:
            logger.warning(f"sendRichMessage tutorial failed, falling back: {resp_text}")
            fallback = (
                f'<tg-emoji emoji-id="6131886699254388574">📌</tg-emoji> <b>{title_text}</b>\n\n'
                f'📊 <b>{step_title}</b>\n'
                + "\n".join(steps)
                + f'\n\n<blockquote>'
                f'📌 <b>{lbl_upi}:</b> <code>{html.escape(upi_val)}</code>\n'
                f'⏱ <b>{lbl_time}:</b> {val_time}\n'
                f'📌 <b>{lbl_proof}:</b> {val_proof}'
                f'</blockquote>\n\n'
                f'⚠️ {warn_text}\n'
                f'📌 {help_prefix}{support_handle}'
            )
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=fallback,
                reply_markup=markup,
                parse_mode="HTML",
            )

    elif data in ["menu_support", "menu_download", "menu_pay_proof"]:
        support_val = db.get_setting("support_link", "@Karan").strip() or "@Karan"
        proof_val = db.get_setting("pay_proof_link", "").strip()
        keyboard = []
        if data == "menu_support":
            text = f"💬 <b>SUPPORT</b>\n\nContact: <b>{html.escape(support_val)}</b>"
            if support_val.startswith(("http://", "https://")):
                keyboard.append([CB("💬 Open Support", style="success", url=support_val)])
            elif support_val.startswith("@") and len(support_val) > 1:
                keyboard.append([CB("💬 Message Support", style="success", url=f"https://t.me/{support_val[1:]}")])
        elif data == "menu_pay_proof":
            if proof_val:
                text = f"📸 <b>PAY PROOF</b>\n\nLink: <b>{html.escape(proof_val)}</b>"
                if proof_val.startswith(("http://", "https://")):
                    keyboard.append([CB("📸 Open Pay Proof", style="success", url=proof_val)])
                elif proof_val.startswith("@") and len(proof_val) > 1:
                    keyboard.append([CB("📸 Open Pay Proof", style="success", url=f"https://t.me/{proof_val[1:]}")])
            else:
                text = "📸 <b>PAY PROOF</b>\n\n<i>Abhi Pay Proof link set nahi hai. Admin Panel → Change Links se set kar sakte ho.</i>"
        else:
            text = f"<tg-emoji emoji-id=\"6073116574389113063\">⭐</tg-emoji> <b>Download</b>\n\n<a href='https://t.me/PAIDGROUPKARAN'>Get Latest Apk</a>"
        keyboard.append([CB("🔙 BACK", style="danger", callback_data="back_to_menu")])
        await show_menu_text(query, context, text, InlineKeyboardMarkup(keyboard))
    
    else:
        logger.warning(f"⚠️ Unknown callback: {data}")
        await query.answer("⚠️ Unknown action", show_alert=True)

# ============================================
# MAIN
# ============================================

async def handle_payment_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history_id = context.user_data.get("pending_proof_order_id")
    if not history_id:
        return
    if not update.message or not update.message.photo:
        return
    row = db.get_history_row(history_id)
    if not row:
        context.user_data.pop("pending_proof_order_id", None)
        return
    _, order_uid, prod_name, plan_name, price, current_key, _ = row
    if current_key not in ("⏳ Pending Payment", "⏳ Pending Delivery"):
        context.user_data.pop("pending_proof_order_id", None)
        return

    context.user_data.pop("pending_proof_order_id", None)
    db.update_history_key(history_id, "⏳ Waiting Approval")
    uname = update.effective_user.username or "User"
    disp_name = format_display_name(prod_name)
    amt_str = f"{float(price):.0f}" if float(price).is_integer() else f"{float(price):.2f}"
    photo_id = update.message.photo[-1].file_id

    owner_kb = InlineKeyboardMarkup([
        [CB("🔑 Send Key", style="success", callback_data=encode_cb("admin_sendkey", history_id)),
         CB("❌ Reject", style="danger", callback_data=encode_cb("admin_reject", history_id))]
    ])
    for oid in get_owner_ids():
        try:
            await context.bot.send_photo(
                chat_id=int(oid),
                photo=photo_id,
                caption=(
                    f"📸 <b>PAYMENT SCREENSHOT! (#{history_id})</b>\n"
                    f"━━━━━━━━━━━━━━━━━━\n"
                    f"👤 <b>User:</b> @{html.escape(uname)} (<code>{order_uid}</code>)\n"
                    f"📦 <b>Product:</b> {html.escape(disp_name)}\n"
                    f"⏳ <b>Plan:</b> {html.escape(str(plan_name))}\n"
                    f"💰 <b>Amount:</b> ₹{amt_str}"
                ),
                reply_markup=owner_kb,
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Could not forward screenshot #{history_id} to owner {oid}: {e}")

    await update.message.reply_text(
        f"✅ <b>SCREENSHOT RECEIVED!</b>\n\n"
        f"🆔 <b>Order ID:</b> <code>{history_id}</code>\n"
        f"📦 <b>Product:</b> {html.escape(disp_name)}\n"
        f"💰 <b>Amount:</b> ₹{amt_str}\n\n"
        f"⏳ Payment approve hone par aapko key / link bhej diya jayega!",
        reply_markup=InlineKeyboardMarkup([[CB("🏠 Main Menu", style="primary", callback_data="back_to_menu")]]),
        parse_mode="HTML"
    )

async def handle_incoming_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user:
        return
    if is_owner(update.effective_user.id):
        await handle_admin_message(update, context)
    elif update.message and update.message.photo:
        await handle_payment_screenshot(update, context)

def start_health_server():
    port_str = os.getenv("PORT", "").strip()
    if not port_str:
        return
    port = int(port_str)
    body = b"OK - Bot is running"

    class HealthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_HEAD(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    print(f" Health server listening on port {port} (GET + HEAD)")

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    if not TOKEN:
        raise SystemExit("ERROR: TOKEN environment variable is missing! Set it in .env or host env vars.")
    if not ADMIN_ID:
        raise SystemExit("ERROR: ADMIN_ID environment variable is missing! Set it in .env or host env vars.")

    print("="*50)
    print("  BOT - BUTTONS PREMIUM, CAPTION NORMAL")
    print("  RANDOM AMOUNT FEATURE ENABLED")
    print("="*50)
    print(f"  UPI: {RECEIVER_UPI}")
    print(f"  Gmail: {GMAIL_USER}")
    print(f"  Min Amount: ₹{MIN_AMOUNT}")
    print("="*50)
    print("  Buttons = Premium Emojis Only")
    print("  Caption = Normal Emojis (as before)")
    print("  Random Amount = Enabled")
    print("="*50)
    
    db = Database()
    db.init_products()
    start_health_server()
    
    request = HTTPXRequest(
        connection_pool_size=8,
        connect_timeout=60.0,
        read_timeout=60.0,
        write_timeout=60.0,
    )
    
    app = Application.builder().token(TOKEN).request(request).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("addproduct", add_product))
    app.add_handler(CommandHandler("broadcast", broadcast_start))
    app.add_handler(CommandHandler("cancel", broadcast_cancel))
    app.add_handler(CallbackQueryHandler(handle_callbacks))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_incoming_message))
    
    monitor = EmailMonitor(db, app.bot)
    monitor.start()
    
    print(" Bot is running!")
    print(" Buttons: Premium Emojis")
    print(" Caption: Normal Emojis")
    app.run_polling(drop_pending_updates=True)