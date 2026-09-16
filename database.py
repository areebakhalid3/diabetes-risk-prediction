import os
import sqlite3
import json
import config

def get_connection():
    """Open a connection to the application database."""

    # Needed later for Railway when DATABASE_PATH is /data/diabetes.db
    parent_dir = os.path.dirname(config.DATABASE_PATH)

    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    conn = sqlite3.connect(
        config.DATABASE_PATH,
        timeout=30
    )

    conn.execute("PRAGMA foreign_keys = ON")

    return conn

def init_db():
    """Create all tables and seed default lookup data."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA synchronous=NORMAL;")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            timestamp TEXT,
            age INTEGER,
            gender TEXT,
            bmi REAL,
            hypertension INTEGER,
            heart_disease INTEGER,
            smoking_history TEXT,
            blood_glucose_level INTEGER,
            prediction TEXT,
            probability REAL,
            email_sent INTEGER DEFAULT 0,
            is_demo INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Migration for older databases created before is_demo existed
    cursor.execute("PRAGMA table_info(predictions)")
    prediction_columns = {
        row[1]
        for row in cursor.fetchall()
    }

    if "is_demo" not in prediction_columns:
        cursor.execute("""
            ALTER TABLE predictions
            ADD COLUMN is_demo INTEGER DEFAULT 0
        """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE,

            enable_breakfast INTEGER DEFAULT 0,
            breakfast_time TEXT DEFAULT '08:00:00',

            enable_lunch INTEGER DEFAULT 0,
            lunch_time TEXT DEFAULT '13:00:00',

            enable_dinner INTEGER DEFAULT 0,
            dinner_time TEXT DEFAULT '19:00:00',

            enable_exercise INTEGER DEFAULT 0,
            exercise_time TEXT DEFAULT '18:00:00',

            dietary_preference TEXT DEFAULT 'balanced',

            created_at TEXT,
            updated_at TEXT,

            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meal_suggestions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meal_type TEXT,
            meal_name TEXT,
            description TEXT,
            calories INTEGER,
            prep_time INTEGER,
            dietary_preference TEXT,
            is_active INTEGER DEFAULT 1
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS exercise_suggestions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exercise_name TEXT,
            duration_minutes INTEGER,
            difficulty TEXT,
            calories_burn_estimate INTEGER,
            instructions TEXT,
            is_active INTEGER DEFAULT 1
        )
    """)

    #Seed default lookup data only if tables are empty
    _seed_defaults(cursor)
    _seed_demo_predictions(cursor)

    conn.commit()
    conn.close()

    print("Database ready with all tables")

#default data

def _seed_defaults(cursor):
    """Insert default meals and exercises if tables are empty."""

    cursor.execute("SELECT COUNT(*) FROM meal_suggestions")

    if cursor.fetchone()[0] == 0:
        default_meals = [
            (
                "breakfast",
                "Oatmeal with Berries",
                "Rolled oats topped with fresh berries and a drizzle of honey",
                350,
                10,
                "balanced"
            ),
            (
                "breakfast",
                "Greek Yogurt Parfait",
                "Greek yogurt with granola and mixed berries",
                320,
                5,
                "balanced"
            ),
            (
                "lunch",
                "Grilled Chicken Salad",
                "Grilled chicken breast over mixed greens with vinaigrette",
                450,
                15,
                "balanced"
            ),
            (
                "lunch",
                "Quinoa Bowl",
                "Quinoa with roasted vegetables and tahini dressing",
                420,
                20,
                "vegetarian"
            ),
            (
                "dinner",
                "Baked Salmon with Vegetables",
                "Salmon fillet baked with asparagus and cherry tomatoes",
                500,
                25,
                "balanced"
            ),
            (
                "dinner",
                "Lentil Soup",
                "Hearty lentil soup with vegetables and spices",
                380,
                30,
                "vegetarian"
            ),
        ]

        cursor.executemany("""
            INSERT INTO meal_suggestions (
                meal_type,
                meal_name,
                description,
                calories,
                prep_time,
                dietary_preference
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, default_meals)

    cursor.execute("SELECT COUNT(*) FROM exercise_suggestions")

    if cursor.fetchone()[0] == 0:
        default_exercises = [
            (
                "Brisk Walking",
                30,
                "Easy",
                150,
                "Walk at a comfortable brisk pace."
            ),
            (
                "Yoga",
                20,
                "Easy",
                100,
                "Perform gentle stretching and breathing exercises."
            ),
            (
                "Cycling",
                30,
                "Moderate",
                250,
                "Cycle at a comfortable steady pace."
            ),
        ]

        cursor.executemany("""
            INSERT INTO exercise_suggestions (
                exercise_name,
                duration_minutes,
                difficulty,
                calories_burn_estimate,
                instructions
            )
            VALUES (?, ?, ?, ?, ?)
        """, default_exercises)

def _seed_demo_predictions(cursor):
    """
    Seed safe demo prediction records into a fresh database.

    Demo records have no user account attached and are clearly marked
    with is_demo = 1.
    """

    cursor.execute(
        "SELECT COUNT(*) FROM predictions WHERE is_demo = 1"
    )

    if cursor.fetchone()[0] > 0:
        return

    demo_file = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "demo_predictions.json"
    )

    if not os.path.exists(demo_file):
        print("No demo_predictions.json found; skipping demo data.")
        return

    with open(demo_file, "r", encoding="utf-8") as file:
        demo_predictions = json.load(file)

    rows = []

    for item in demo_predictions:
        rows.append((
            None,  # no fake user account
            item["timestamp"],
            item["age"],
            item["gender"],
            item["bmi"],
            item["hypertension"],
            item["heart_disease"],
            item["smoking_history"],
            item["blood_glucose_level"],
            item["prediction"],
            item["probability"],
            0,     # email_sent
            1      # is_demo
        ))

    cursor.executemany("""
        INSERT INTO predictions (
            user_id,
            timestamp,
            age,
            gender,
            bmi,
            hypertension,
            heart_disease,
            smoking_history,
            blood_glucose_level,
            prediction,
            probability,
            email_sent,
            is_demo
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, rows)

    print(f"Seeded {len(rows)} demo predictions.")

def get_meal_suggestion(meal_type, dietary_preference):
    """
    Return a random active meal matching the requested preference.
    Falls back to a balanced meal when necessary.
    """

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT
                meal_name,
                description,
                calories,
                prep_time
            FROM meal_suggestions
            WHERE meal_type = ?
              AND dietary_preference = ?
              AND is_active = 1
            ORDER BY RANDOM()
            LIMIT 1
        """, (meal_type, dietary_preference))

        result = cursor.fetchone()

        if not result:
            cursor.execute("""
                SELECT
                    meal_name,
                    description,
                    calories,
                    prep_time
                FROM meal_suggestions
                WHERE meal_type = ?
                  AND dietary_preference = 'balanced'
                  AND is_active = 1
                ORDER BY RANDOM()
                LIMIT 1
            """, (meal_type,))

            result = cursor.fetchone()

        if not result:
            cursor.execute("""
                SELECT
                    meal_name,
                    description,
                    calories,
                    prep_time
                FROM meal_suggestions
                WHERE meal_type = ?
                  AND is_active = 1
                ORDER BY RANDOM()
                LIMIT 1
            """, (meal_type,))

            result = cursor.fetchone()

        if not result:
            return None

        return {
            "meal_name": result[0],
            "description": result[1],
            "calories": result[2],
            "prep_time": result[3],
        }

    except Exception as e:
        print(f"Error getting meal suggestion: {e}")
        return None

    finally:
        conn.close()

def get_exercise_suggestion():
    """Return a random active exercise suggestion."""

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT
                exercise_name,
                duration_minutes,
                difficulty,
                calories_burn_estimate,
                instructions
            FROM exercise_suggestions
            WHERE is_active = 1
            ORDER BY RANDOM()
            LIMIT 1
        """)

        result = cursor.fetchone()

        if not result:
            return None

        return {
            "exercise_name": result[0],
            "duration_minutes": result[1],
            "difficulty": result[2],
            "calories_burn_estimate": result[3],
            "instructions": result[4],
        }

    except Exception as e:
        print(f"Error getting exercise suggestion: {e}")
        return None

    finally:
        conn.close()

if __name__ == "__main__":
    init_db()