import sqlite3
import pandas as pd
import numpy as np
from scipy.stats import pearsonr
import logging

DB_FILENAME = 'steam_data.db'

MIN_REVIEWS_FOR_RATING = 100

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_data_from_db(db_path):
    logging.info(f"Подключаемся к базе данных '{db_path}' и загружаем данные...")
    with sqlite3.connect(db_path) as conn:
        query = """
        SELECT
            r.hours_played, r.voted_up, g.name AS game_name, g.genre AS game_genre
        FROM reviews r
        JOIN games g ON r.app_id = g.app_id;
        """

        df = pd.read_sql_query(query, conn)
        df.dropna(subset=['voted_up'], inplace=True)
        df['voted_up'] = df['voted_up'].astype(int)

    logging.info(f"Загружено {len(df)} записей.")
    return df

def display_review_counts(df):
    logging.info("--- Распределение отзывов по играм ---")

    review_counts = df['game_name'].value_counts().reset_index()
    review_counts.columns = ['game_name', 'review_count']
    review_counts = review_counts.sort_values(by='review_count', ascending=False)

    print("\n📊 Количество отзывов, собранных для каждой игры:")
    print(review_counts.to_string(index=False))
    return review_counts

def calculate_game_ratings(df):
    logging.info("\n--- Расчет рейтинга игр ---")

    game_stats = df.groupby('game_name').agg(
        total_reviews=('voted_up', 'count'),
        positive_reviews=('voted_up', 'sum')
    ).reset_index()

    game_stats = game_stats[game_stats['total_reviews'] >= MIN_REVIEWS_FOR_RATING]

    game_stats['positive_percentage'] = (game_stats['positive_reviews'] / game_stats['total_reviews']) * 100
    game_stats['positive_percentage'] = game_stats['positive_percentage'].round(2)

    top_10_loved = game_stats.sort_values(by='positive_percentage', ascending=False).head(10)
    top_10_hated = game_stats.sort_values(by='positive_percentage', ascending=True).head(10)

    print("\nТоп-10 игр с самым ВЫСОКИМ процентом положительных рекомендаций:")
    print(top_10_loved[['game_name', 'positive_percentage', 'total_reviews']].to_string(index=False))

    print("\nТоп-10 игр с самым НИЗКИМ процентом положительных рекомендаций:")
    print(top_10_hated[['game_name', 'positive_percentage', 'total_reviews']].to_string(index=False))

    return top_10_loved, top_10_hated

def check_correlation_hypothesis(df):
    logging.info("\n--- Проверка гипотезы о корреляции ---")

    q99 = df['hours_played'].quantile(0.99)
    df_filtered = df[df['hours_played'] <= q99].copy()
    df_filtered['hours_played_log'] = np.log1p(df_filtered['hours_played'])

    corr, p_value = pearsonr(df_filtered['hours_played_log'], df_filtered['voted_up'])

    print(f"\nГипотеза: чем больше наиграно часов, тем ниже оценка (voted_up).")
    print(f"Коэффициент корреляции Пирсона: {corr:.4f}")
    print(f"P-значение (p-value): {p_value:.4f}")

    print("\nИнтерпретация:")
    if abs(corr) < 0.1:
        print("Коэффициент корреляции очень близок к нулю. ЛИНЕЙНАЯ связь практически отсутствует.")
    elif corr < 0:
        print(
            f"Коэффициент корреляции ({corr:.4f}) отрицательный. Есть слабая тенденция к снижению оценки с ростом часов.")
    else:
        print(
            f"Коэффициент корреляции ({corr:.4f}) положительный. Есть слабая тенденция к повышению оценки с ростом часов.")

    if p_value < 0.05:
        print("P-значение < 0.05, результат является статистически значимым.")
    else:
        print("P-значение >= 0.05, результат не является статистически значимым.")

    return corr, p_value

if __name__ == "__main__":
    full_df = load_data_from_db(DB_FILENAME)

    if not full_df.empty:

        display_review_counts(full_df)

        calculate_game_ratings(full_df)

        check_correlation_hypothesis(full_df)

        logging.info("\n--- Анализ завершен ---")
    else:
        logging.error("Не удалось загрузить данные. Анализ невозможен.")