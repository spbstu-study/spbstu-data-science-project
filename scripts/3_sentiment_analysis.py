import sqlite3
import pandas as pd
import torch
import logging
from transformers import pipeline
from tqdm import tqdm

DB_FILENAME = 'steam_data.db'
MODEL_NAME = "blanchefort/rubert-base-cased-sentiment-rusentiment"
BATCH_SIZE = 128

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def initialize_pipeline():
    device = 0 if torch.cuda.is_available() else -1
    logging.info(f"Используемое устройство: {'GPU' if device == 0 else 'CPU'}")
    sentiment_pipeline = pipeline('sentiment-analysis', model=MODEL_NAME, device=device)
    logging.info(f"Модель '{MODEL_NAME}' успешно загружена.")
    return sentiment_pipeline

def prepare_database(conn):
    cursor = conn.cursor()
    try:
        cursor.execute("ALTER TABLE reviews ADD COLUMN sentiment TEXT")
        conn.commit()
        logging.info("Столбец 'sentiment' успешно добавлен в таблицу 'reviews'.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            logging.info("Столбец 'sentiment' уже существует в таблице 'reviews'.")
        else:
            raise e

def analyze_and_update_reviews(conn, sentiment_pipeline):
    logging.info("Загружаем необработанные отзывы из базы данных...")
    df = pd.read_sql_query("SELECT review_id, review_text FROM reviews WHERE sentiment IS NULL", conn)

    if df.empty:
        logging.info("Все отзывы уже обработаны. Завершаем работу.")
        return

    logging.info(f"Найдено {len(df)} новых отзывов для анализа.")

    cursor = conn.cursor()

    for i in tqdm(range(0, len(df), BATCH_SIZE), desc="Анализ и обновление БД"):

        batch_df = df.iloc[i:i + BATCH_SIZE]

        batch_texts = batch_df['review_text'].tolist()

        results = sentiment_pipeline(batch_texts, truncation=True, max_length=512, padding=True)

        sentiments = [result['label'].upper() for result in results]
        review_ids = batch_df['review_id'].tolist()
        updates_for_batch = list(zip(sentiments, review_ids))

        cursor.executemany("UPDATE reviews SET sentiment = ? WHERE review_id = ?", updates_for_batch)


        conn.commit()


    logging.info(f"База данных успешно обновлена. Обработано {len(df)} записей.")

if __name__ == "__main__":
    logging.info("--- Начало работы скрипта сентимент-анализа ---")

    sentiment_model_pipeline = initialize_pipeline()

    with sqlite3.connect(DB_FILENAME) as connection:
        prepare_database(connection)
        analyze_and_update_reviews(connection, sentiment_model_pipeline)

    logging.info("--- Скрипт сентимент-анализа завершил работу ---")