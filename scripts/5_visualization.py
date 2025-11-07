# 1. Импорт библиотек
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import logging

# --- НАСТРОЙКИ ---
DB_FILENAME = 'steam_data.db'
RESULTS_DIR = '../results/'  # Графики будут сохраняться в папку 'results' на уровень выше

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# 2. Функция для загрузки данных
def load_data(db_path):
    """
    Загружает и объединяет данные из базы данных.
    """
    logging.info("Загружаем данные из БД...")
    with sqlite3.connect(db_path) as conn:
        query = """
        SELECT
            r.voted_up,
            g.name AS game_name,
            g.genre AS game_genre
        FROM reviews r
        JOIN games g ON r.app_id = g.app_id;
        """
        df = pd.read_sql_query(query, conn)
        df.dropna(subset=['voted_up'], inplace=True)
        df['voted_up'] = df['voted_up'].astype(int)
    logging.info(f"Загружено {len(df)} записей.")
    return df


# 3. Функция для создания и сохранения графика рейтинга игр
def create_game_rating_chart(df, output_path):
    """
    Создает столбчатую диаграмму рейтинга игр по % положительных рекомендаций.
    """
    logging.info("Создаем график рейтинга игр...")
    game_stats = df.groupby('game_name').agg(
        total_reviews=('voted_up', 'count'),
        positive_reviews=('voted_up', 'sum')
    ).reset_index()

    game_stats['positive_percentage'] = (game_stats['positive_reviews'] / game_stats['total_reviews']) * 100

    # Сортируем для красивого отображения на графике
    game_stats = game_stats.sort_values('positive_percentage', ascending=False)

    # Настройка визуализации
    plt.style.use('seaborn-v0_8-whitegrid')  # Стиль графика
    plt.figure(figsize=(12, 8))  # Размер картинки

    # Создаем саму диаграмму
    ax = sns.barplot(x='game_name', y='positive_percentage', data=game_stats, palette='viridis')

    # Добавляем подписи и заголовки
    ax.set_title('Рейтинг игр по проценту положительных рекомендаций', fontsize=16)
    ax.set_xlabel('Название игры', fontsize=12)
    ax.set_ylabel('Процент положительных рекомендаций (%)', fontsize=12)
    ax.set_ylim(75, 100)  # Устанавливаем лимит по Y, чтобы разница была нагляднее

    # Поворачиваем подписи игр для лучшей читаемости
    plt.xticks(rotation=45, ha='right')

    # Сохраняем файл
    plt.tight_layout()  # Чтобы все элементы поместились
    plt.savefig(output_path)
    logging.info(f"График рейтинга игр сохранен в: {output_path}")


# 4. Функция для создания и сохранения графика по жанрам
def create_genre_rating_chart(df, output_path):
    """
    Создает столбчатую диаграмму рейтинга жанров по % положительных рекомендаций.
    """
    logging.info("Создаем график анализа по жанрам...")
    genre_stats = df.groupby('game_genre').agg(
        total_reviews=('voted_up', 'count'),
        positive_reviews=('voted_up', 'sum')
    ).reset_index()

    genre_stats['positive_percentage'] = (genre_stats['positive_reviews'] / genre_stats['total_reviews']) * 100
    genre_stats = genre_stats.sort_values('positive_percentage', ascending=False)

    plt.figure(figsize=(12, 8))
    ax = sns.barplot(x='game_genre', y='positive_percentage', data=genre_stats, palette='plasma')

    ax.set_title('Рейтинг жанров по проценту положительных рекомендаций', fontsize=16)
    ax.set_xlabel('Жанр', fontsize=12)
    ax.set_ylabel('Процент положительных рекомендаций (%)', fontsize=12)
    ax.set_ylim(75, 100)

    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(output_path)
    logging.info(f"График по жанрам сохранен в: {output_path}")


# 5. Основной блок
if __name__ == "__main__":
    # Убедимся, что папка для результатов существует
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)

    dataframe = load_data(DB_FILENAME)

    if not dataframe.empty:
        # Создаем и сохраняем первый график
        create_game_rating_chart(dataframe, os.path.join(RESULTS_DIR, 'game_rating_chart.png'))

        # Создаем и сохраняем второй график
        create_genre_rating_chart(dataframe, os.path.join(RESULTS_DIR, 'genre_rating_chart.png'))

        logging.info("--- Визуализация успешно завершена ---")
    else:
        logging.error("Не удалось загрузить данные. Создание графиков невозможно.")