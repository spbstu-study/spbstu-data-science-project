import sqlite3
import pandas as pd
import logging

CSV_FILENAME = 'steam_reviews.csv'
DB_FILENAME = 'steam_data.db'


GAMES_DATA = {
    730: {'name': 'Counter-Strike 2', 'genre': 'Tactical Shooter'},
    570: {'name': 'Dota 2', 'genre': 'MOBA'},
    1091500: {'name': 'Cyberpunk 2077', 'genre': 'Action RPG'},
    292030: {'name': 'The Witcher 3: Wild Hunt', 'genre': 'Action RPG'},
    271590: {'name': 'Grand Theft Auto V', 'genre': 'Action-Adventure'},
    1086940: {'name': "Baldur's Gate 3", 'genre': 'CRPG'},
    1174180: {'name': 'Red Dead Redemption 2', 'genre': 'Action-Adventure'},
    413150: {'name': 'Stardew Valley', 'genre': 'Simulation'},
    1245620: {'name': 'ELDEN RING', 'genre': 'Action RPG'},
    105600: {'name': 'Terraria', 'genre': 'Sandbox'}
}

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def create_database_schema(conn):
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS games (
            app_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            genre TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            review_id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id INTEGER NOT NULL,
            review_text TEXT NOT NULL,
            hours_played REAL,
            voted_up BOOLEAN,
            FOREIGN KEY (app_id) REFERENCES games (app_id)
        )
    ''')

    conn.commit()
    logging.info("Схема базы данных успешно создана (или уже существовала).")

def populate_database(conn):
    cursor = conn.cursor()

    games_to_insert = [(app_id, data['name'], data['genre']) for app_id, data in GAMES_DATA.items()]
    cursor.executemany("INSERT OR IGNORE INTO games (app_id, name, genre) VALUES (?, ?, ?)", games_to_insert)
    conn.commit()
    logging.info(f"Таблица 'games' заполнена. Добавлено/обновлено {len(games_to_insert)} записей.")

    logging.info(f"Читаем данные из файла '{CSV_FILENAME}'...")
    try:
        df_reviews = pd.read_csv(CSV_FILENAME)

        df_reviews.dropna(subset=['review_text'], inplace=True)

        df_reviews.to_sql('reviews', conn, if_exists='append', index=False)

        logging.info(f"Таблица 'reviews' успешно заполнена. Загружено {len(df_reviews)} отзывов.")

    except FileNotFoundError:
        logging.error(f"Ошибка: Файл '{CSV_FILENAME}' не найден. Убедитесь, что скрипт сбора данных отработал успешно.")
    except Exception as e:
        logging.error(f"Произошла ошибка при загрузке данных в таблицу 'reviews': {e}")

if __name__ == "__main__":
    logging.info(f"--- Начинаем работу с базой данных '{DB_FILENAME}' ---")

    with sqlite3.connect(DB_FILENAME) as connection:
        create_database_schema(connection)
        populate_database(connection)

    logging.info("--- Работа с базой данных завершена ---")