import os
import sqlite3
import threading
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import telebot

# -------------------- الإعدادات الأساسية --------------------
BOT_TOKEN = os.environ.get('BOT_TOKEN')
ADMIN_PASS = os.environ.get('ADMIN_PASS')
PORT = int(os.environ.get('PORT', 8080))  # اقرأ المنفذ من البيئة أو استخدم 8080

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)
CORS(app, origins=['https://zaen1993.github.io'])  # اسمح فقط لموقعك

# -------------------- قاعدة البيانات --------------------
def init_db():
    with sqlite3.connect('data.db') as c:
        c.execute('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,user TEXT,last TIMESTAMP)')
        c.execute('CREATE TABLE IF NOT EXISTS admins(uid INTEGER PRIMARY KEY)')
        c.execute('CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY AUTOINCREMENT,sname TEXT,score INTEGER,total INTEGER,time TEXT,ts TIMESTAMP)')
init_db()

def get_db():
    return sqlite3.connect('data.db', check_same_thread=False)

def is_admin(uid):
    with get_db() as c:
        return c.execute('SELECT uid FROM admins WHERE uid=?', (uid,)).fetchone() is not None

def get_admins():
    with get_db() as c:
        return [r[0] for r in c.execute('SELECT uid FROM admins').fetchall()]

# -------------------- API لاستقبال النتائج --------------------
@app.route('/api/submit', methods=['POST'])
def submit():
    try:
        data = request.json
        name = data.get('name', '')
        score = data.get('score', 0)
        total = data.get('total', 0)
        elapsed = data.get('time', '')
        with get_db() as c:
            c.execute('INSERT INTO results(sname,score,total,time,ts) VALUES(?,?,?,?,?)',
                      (name, score, total, elapsed, datetime.now()))
        for admin in get_admins():
            try:
                bot.send_message(admin, f"📊 {name}\n✅ {score}/{total}\n⏱ {elapsed}")
            except:
                pass
        return jsonify({'status': 'ok'}), 200
    except Exception:
        return jsonify({'status': 'error'}), 500

@app.route('/')
def home():
    return '1'  # تأكيد أن الخدمة تعمل

# -------------------- أوامر البوت --------------------
@bot.message_handler(commands=['start'])
def start(message):
    with get_db() as c:
        c.execute('INSERT OR REPLACE INTO users(id,name,user,last) VALUES(?,?,?,?)',
                  (message.from_user.id, message.from_user.first_name, message.from_user.username, datetime.now()))
    bot.reply_to(message, '👋 مرحباً بك في بوت الدعم التعليمي')

@bot.message_handler(commands=['login'])
def login(message):
    try:
        if message.text.split()[1] == ADMIN_PASS:
            with get_db() as c:
                c.execute('INSERT OR IGNORE INTO admins(uid) VALUES(?)', (message.from_user.id,))
            bot.reply_to(message, '✅ تم تسجيلك كمشرف')
        else:
            bot.reply_to(message, '❌ كلمة سر خاطئة')
    except:
        bot.reply_to(message, '❌ خطأ في الإدخال')

@bot.message_handler(commands=['admins'])
def list_admins(message):
    if not is_admin(message.from_user.id):
        return
    admins = get_admins()
    if not admins:
        bot.reply_to(message, 'لا يوجد مشرفون حالياً')
    else:
        bot.reply_to(message, f'👥 المشرفون: {len(admins)}')

# -------------------- التشغيل --------------------
if __name__ == '__main__':
    # تشغيل البوت في خيط منفصل
    t = threading.Thread(target=lambda: bot.polling(non_stop=True))
    t.start()
    # تشغيل خادم Flask على المنفذ المحدد
    app.run(host='0.0.0.0', port=PORT)