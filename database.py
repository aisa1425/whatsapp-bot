import sqlite3
import re
import random
import logging
from contextlib import contextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_NAME = "shari3ah.db"

SHEIKH_ALIASES = {
    "أحمد بن أحمد شملان": ["أحمد بن أحمد شملان", "أحمد شملان", "احمد شملان"],
    "إيهاب بن أحمد العريقي": ["إيهاب بن أحمد العريقي", "ايهاب بن احمد العريقي", "إيهاب العريقي", "ايهاب العريقي", "إيهاب بن محمد العريقي"],
    "بكري بن محمد اليافعي": ["بكري بن محمد اليافعي", "بكري اليافعي", "الشيخ بكري"],
    "بلال بن حيدر": ["بلال بن حيدر", "بلال حيدر"],
    "توفيق بن مهدي الشريفي": ["توفيق بن مهدي الشريفي", "توفيق الشريفي", "الشيخ توفيق"],
    "حميد بن جملان الحاشدي": ["حميد بن جملان الحاشدي", "حميد الحاشدي", "حميد جملان"],
    "أحمد بن ثابت الوصابي": ["أحمد بن ثابت الوصابي", "أحمد الوصابي", "احمد الوصابي"],
    "إبراهيم بن عبد الله السالمي": ["إبراهيم بن عبد الله السالمي", "إبراهيم السالمي", "ابراهيم السالمي"],
    "سياف حسين العياشي": ["سياف حسين العياشي", "سياف العياشي", "سياف بن حسين"],
    "حسين بن مسعود اللودري": ["حسين بن مسعود اللودري", "حسين اللودري"],
    "رشاد بن أمين الحبيشي": ["رشاد بن أمين الحبيشي", "رشاد الحبيشي"],
    "صالح بن عبدالله الغشامي": ["صالح بن عبدالله الغشامي", "صالح الغشامي"],
    "عادل بن أحمد المشوري": ["عادل بن أحمد المشوري", "عادل المشوري"],
    "عبدالرحمن بن علي العمري": ["عبدالرحمن بن علي العمري", "عبدالرحمن العمري", "عبد الرحمن العمري"],
    "عبدالرحمن بن علي السمحي": ["عبدالرحمن بن علي السمحي", "عبدالرحمن السمحي", "عبد الرحمن السمحي", "الشيخ عبدالرحمن السمحي"],
    "عبد اللطيف بن صالح البقماء": ["عبد اللطيف بن صالح البقماء", "عبداللطيف البقماء", "عبد اللطيف البقماء"],
    "عبدالكريم بن قاسم الدولة": ["عبدالكريم بن قاسم الدولة", "عبدالكريم الدولة", "عبد الكريم الدولة", "عبد الكريم بن قاسم الدولة", "الشيخ عبد الكريم الدولة"],
    "عبد الله بن عبد الله السلفي": ["عبد الله بن عبد الله السلفي", "عبدالله السلفي", "عبد الله السلفي"],
    "عبد الله بن عياش الأهدل": ["عبد الله بن عياش الأهدل", "عبدالله الأهدل", "عبد الله الأهدل"],
    "عثمان بن عبد الله السالمي": ["عثمان بن عبد الله السالمي", "عثمان السالمي"],
    "علي بن أحمد الرازحي": ["علي بن أحمد الرازحي", "علي الرازحي"],
    "عمار بن عبد الله اللضبيبي": ["عمار بن عبد الله اللضبيبي", "عمار اللضبيبي"],
    "فؤاد بن محسن الثلايا": ["فؤاد بن محسن الثلايا", "فؤاد الثلايا", "فؤاد بن محسن"],
    "فاروق بن حميد البرح الإبي": ["فاروق بن حميد البرح الإبي", "فاروق البرح", "فاروق الإبي"],
    "وسام بن حسن الكحلاني": ["وسام بن حسن الكحلاني", "وسام الكحلاني", "وسام بن حسن"],
    "منصور بن محمد الزبيري": ["منصور بن محمد الزبيري", "منصور الزبيري"],
    "وليد بن محمد الغريبي": ["وليد بن محمد الغريبي", "وليد الغريبي"],
    "يحيى بن عبد الله المنصري": ["يحيى بن عبد الله المنصري", "يحيى المنصري"]
}

ALLOWED_FILTERS = ['category', 'level', 'sheikh_name']

@contextmanager
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    try:
        yield conn
    except Exception as e:
        logger.error(f"Database error: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                series_name TEXT, 
                sheikh_name TEXT,
                description TEXT,
                category TEXT,
                level TEXT,
                file_type TEXT,
                file_id TEXT UNIQUE
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY
            )
        ''')
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN lessons_count INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            pass 
            
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS favorites (
                user_id INTEGER,
                lesson_id INTEGER,
                PRIMARY KEY (user_id, lesson_id),
                FOREIGN KEY(lesson_id) REFERENCES lessons(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS search_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT,
                count INTEGER DEFAULT 1
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                lesson_id INTEGER,
                report_text TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                lesson_id INTEGER,
                note_text TEXT,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, lesson_id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bookmarks (
                user_id INTEGER PRIMARY KEY,
                lesson_id INTEGER,
                FOREIGN KEY(lesson_id) REFERENCES lessons(id)
            )
        ''')
        conn.commit()

# --- إدارة المستخدمين ---
def add_user(user_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO users (user_id, lessons_count) VALUES (?, 0)", (user_id,))
        conn.commit()

def increment_user_lesson_count(user_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET lessons_count = lessons_count + 1 WHERE user_id = ?", (user_id,))
        conn.commit()

def get_user_stats(user_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT lessons_count FROM users WHERE user_id = ?", (user_id,))
        result = cursor.fetchone()
        return result[0] if result else 0

def delete_user_account(user_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM favorites WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM user_notes WHERE user_id = ?", (user_id,)) 
        cursor.execute("DELETE FROM bookmarks WHERE user_id = ?", (user_id,)) 
        cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
        conn.commit()

def get_users_count():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        return cursor.fetchone()[0]

def get_all_users():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users")
        return [row[0] for row in cursor.fetchall()]

# --- إدارة الملاحظات ---
def upsert_note(user_id, lesson_id, note_text):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO user_notes (user_id, lesson_id, note_text)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, lesson_id) 
            DO UPDATE SET note_text=excluded.note_text, updated_at=CURRENT_TIMESTAMP
        ''', (user_id, lesson_id, note_text))
        conn.commit()

def get_user_note_for_lesson(user_id, lesson_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT note_text FROM user_notes WHERE user_id = ? AND lesson_id = ?", (user_id, lesson_id))
        result = cursor.fetchone()
        return result[0] if result else None

def get_all_user_notes(user_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT l.title, l.id, n.note_text, l.sheikh_name 
            FROM user_notes n
            JOIN lessons l ON n.lesson_id = l.id
            WHERE n.user_id = ?
            ORDER BY n.updated_at DESC
        ''', (user_id,))
        return cursor.fetchall()

# --- إدارة العلامات المرجعية (Bookmarks) ---
def set_bookmark(user_id, lesson_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO bookmarks (user_id, lesson_id)
            VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET lesson_id=excluded.lesson_id
        ''', (user_id, lesson_id))
        conn.commit()

def get_user_bookmark(user_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT lesson_id FROM bookmarks WHERE user_id = ?", (user_id,))
        result = cursor.fetchone()
        return result[0] if result else None

def update_lesson_series_name(lesson_id, new_series_name):
    """تحديث اسم السلسلة لدرس معين (مستخدم في الأمر fix_series_book)"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE lessons SET series_name = ? WHERE id = ?", (new_series_name, lesson_id))
        conn.commit()

# --- إدارة الدروس ---
def add_lesson(title, series_name, sheikh_name, description, category, level, file_type, file_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # منطق دمج اسم الشيخ
        if sheikh_name != "عام" and sheikh_name not in series_name:
            series_unique_name = f"{series_name} | {sheikh_name}"
        else:
            series_unique_name = series_name

        cursor.execute('SELECT id FROM lessons WHERE file_id = ?', (file_id,))
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute('''
                UPDATE lessons 
                SET title=?, series_name=?, sheikh_name=?, description=?, category=?, level=?, file_type=?
                WHERE file_id=?
            ''', (title, series_unique_name, sheikh_name, description, category, level, file_type, file_id))
            action = "updated"
        else:
            cursor.execute('''
                INSERT INTO lessons (title, series_name, sheikh_name, description, category, level, file_type, file_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (title, series_unique_name, sheikh_name, description, category, level, file_type, file_id))
            action = "added"

        conn.commit()
        return action, series_unique_name

def get_next_lesson(current_id, series_name):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM lessons 
            WHERE series_name = ? AND id > ? 
            ORDER BY id ASC LIMIT 1
        ''', (series_name, current_id))
        return cursor.fetchone()

def get_recent_lessons(limit=10):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM lessons ORDER BY id DESC LIMIT ?
        ''', (limit,))
        return cursor.fetchall()

def update_lesson_title(lesson_id, new_title):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE lessons SET title = ? WHERE id = ?", (new_title, lesson_id))
        conn.commit()
        return cursor.rowcount > 0

def get_courses_by_filter_paginated(filter_type, value, page=1, per_page=10):
    if filter_type not in ALLOWED_FILTERS:
        logger.warning(f"Invalid filter type attempted: {filter_type}")
        return [], 0

    with get_db_connection() as conn:
        cursor = conn.cursor()
        offset = (page - 1) * per_page
        query = f"SELECT series_name, COUNT(*), MIN(id) FROM lessons WHERE {filter_type} = ? GROUP BY series_name ORDER BY series_name ASC LIMIT ? OFFSET ?"
        cursor.execute(query, (value, per_page, offset))
        results = cursor.fetchall()
        
        count_query = f"SELECT COUNT(DISTINCT series_name) FROM lessons WHERE {filter_type} = ?"
        cursor.execute(count_query, (value,))
        total_items = cursor.fetchone()[0]
        
        total_pages = (total_items + per_page - 1) // per_page
        return results, total_pages

# --- الميزات الإضافية ---
def toggle_favorite(user_id, lesson_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM favorites WHERE user_id=? AND lesson_id=?", (user_id, lesson_id))
        exists = cursor.fetchone()
        
        if exists:
            cursor.execute("DELETE FROM favorites WHERE user_id=? AND lesson_id=?", (user_id, lesson_id))
            status = "removed"
        else:
            cursor.execute("INSERT INTO favorites (user_id, lesson_id) VALUES (?, ?)", (user_id, lesson_id))
            status = "added"
        
        conn.commit()
        return status

def get_user_favorites(user_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT l.* FROM lessons l
            JOIN favorites f ON l.id = f.lesson_id
            WHERE f.user_id = ?
        ''', (user_id,))
        return cursor.fetchall()

def add_report(user_id, lesson_id, text):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO reports (user_id, lesson_id, report_text) VALUES (?, ?, ?)", (user_id, lesson_id, text))
        conn.commit()

# --- الدوال المساعدة ---
def log_search(query):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, count FROM search_log WHERE query = ?", (query,))
        row = cursor.fetchone()
        if row:
            cursor.execute("UPDATE search_log SET count = count + 1 WHERE id = ?", (row[0],))
        else:
            cursor.execute("INSERT INTO search_log (query, count) VALUES (?, 1)", (query,))
        conn.commit()

def get_top_searches():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT query, count FROM search_log ORDER BY count DESC LIMIT 5")
        return cursor.fetchall()

def get_series_name_by_id(lesson_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT series_name FROM lessons WHERE id = ?", (lesson_id,))
        result = cursor.fetchone()
        return result[0] if result else None

def get_lessons_in_course(series_unique_name):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM lessons 
            WHERE series_name = ? 
            ORDER BY title ASC
        ''', (series_unique_name,))
        return cursor.fetchall()

def search_lessons(query):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM lessons 
            WHERE title LIKE ? OR description LIKE ? OR series_name LIKE ? OR sheikh_name LIKE ?
            ORDER BY title ASC
        ''', (f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%'))
        return cursor.fetchall()

def get_stats():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM lessons')
        total = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(DISTINCT series_name) FROM lessons')
        courses = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(DISTINCT sheikh_name) FROM lessons WHERE sheikh_name != "عام"')
        sheikhs = cursor.fetchone()[0]
        return total, courses, sheikhs

def get_all_sheikhs():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT DISTINCT sheikh_name FROM lessons WHERE sheikh_name != "عام" ORDER BY sheikh_name ASC')
        return [row[0] for row in cursor.fetchall()]

def get_lesson_by_id(lesson_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM lessons WHERE id = ?', (lesson_id,))
        return cursor.fetchone()

def get_random_lesson():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM lessons ORDER BY RANDOM() LIMIT 1")
        return cursor.fetchone()

def delete_lesson(lesson_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT title FROM lessons WHERE id = ?', (lesson_id,))
        result = cursor.fetchone()
        if result:
            cursor.execute('DELETE FROM lessons WHERE id = ?', (lesson_id,))
            conn.commit()
            return result[0]
        else:
            return None

def extract_metadata(text):
    if not text: return "ملف", "عام", "عام", "عام"
    
    text_lower = text.lower()
    sheikh_name = "عام"
    for official_name, aliases in SHEIKH_ALIASES.items():
        for alias in aliases:
            if alias in text or alias in text_lower:
                sheikh_name = official_name
                break
        if sheikh_name != "عام":
            break
    
    lines = text.split('\n')
    series_name = lines[0] if lines else "بدون عنوان"
    
    # معالجة الفاصل `|` لفصل اسم الشيخ في السطر الأول
    if "|" in series_name:
        series_name = series_name.split("|")[0]
    
    # تنظيف كلمات زائدة في نهاية اسم السلسلة (للأرقام والكلمات المتن)
    # هذا سيجعل "شرح ثلاثة الأصول 1" -> "شرح ثلاثة الأصول"
    # و "شرح ثلاثة الأصول - المتن pdf" -> "شرح ثلاثة الأصول"
    # فيصبحانهم معاً
    # لكن سنتأكد من الحذف إلا إذا كانت في نهاية النص تماماً
    # قائمة الكلمات والمقاطع التي سيتم حذفها إذا جاءت في نهاية السطر الأول
    suffixes_to_remove = [
        r'\s*[-–]?\s*(الجزء|الحلقة|الدرس|المجلد|المجلدات)\s*\d+\s*$', 
        r'\s*[-–]?\s*(جزء|حلقة|درس|مجلد)\s*\d+\s*$', 
        r'\s*[-–]?\s*(متفرعات|متنوعة)\s*$', 
        r'\s*[-–]?\s*(متن|شرح|ملخص|نص)\s*$', 
        r'\s*[-–]?\s*(شرح|ملخص|نص)\s*$'
    ]
    
    # سنقوم بالحذف هذه اللواحق فقط إذا وجدتها في *نهاية* النص
    for pattern in suffixes_to_remove:
        series_name = re.sub(pattern, '', series_name, flags=re.IGNORECASE)
    
    series_name = re.sub(r'[\(\[\-]?\s*\d+\s*[\)\]\-]?', '', series_name)
    series_name = re.sub(r'وهو الأخير', '', series_name)
    series_name = re.sub(r'\s*[\-]?\s*(مقدمة|تمهيد)\s*', '', series_name)
    
    series_name = series_name.strip(" -[]():_").strip()
    if len(series_name) < 3: series_name = "دروس عامة"

    # استخراج المستوى
    level = "عام"
    if "#المستوى_الأول" in text or "#المستوى_الاول" in text or "#مستوى_1" in text: level = "المستوى الأول"
    elif "#المستوى_الثاني" in text or "#المستوى_الثاني" in text or "#مستوى_2" in text: level = "المستوى الثاني"
    elif "#المستوى_الثالث" in text or "#مستوى_3" in text: level = "المستوى الثالث"
    elif "#المستوى_الرابع" in text or "#مستوى_4" in text: level = "المستوى الرابع"
    
    if level == "عام":
        if "دورة" in text_lower or "متنوعة" in text_lower or "#دورات_متنوعة" in text_lower:
            level = "دورات متنوعة"

    categories_list = [
        "#أصول_الفقه", "#اصول_الفقه", 
        "#أصول_التفسير", "#اصول_التفسير",
        "#علوم_الحديث", "#متون_الحديث",
        "#علوم_القرآن", "#علوم_القران", 
        "#التفسير", "#التجويد", "#الفقه", "#المواريث", "#النحو", 
        "#البلاغة", "#الصرف", "#التوحيد", "#العقيدة", "#السيرة", 
        "#الآداب"
    ]
    
    category = "عام"
    for cat in categories_list:
        if cat in text:
            category = cat.replace("#", "").replace("_", " ")
            break
            
    return series_name, sheikh_name, level, category