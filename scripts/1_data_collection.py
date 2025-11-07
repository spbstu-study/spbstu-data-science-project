import asyncio
import aiohttp
import csv
import logging
import time


APP_IDS = [730, 570, 1091500, 292030, 271590, 1086940, 1174180, 413150, 1245620, 105600]

MAX_REVIEWS_PER_APP = 50000

REVIEWS_PER_REQUEST = 100

OUTPUT_FILENAME = 'steam_reviews.csv'
API_ENDPOINT_URL = 'https://store.steampowered.com/appreviews/'

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def fetch_and_write_reviews(session, app_id, csv_writer):
    reviews_collected = 0
    cursor = '*'

    logging.info(f"[AppID-{app_id}] Начинаем сбор...")

    while reviews_collected < MAX_REVIEWS_PER_APP:
        params = {
            'json': '1',
            'language': 'russian',
            'filter': 'recent',
            'num_per_page': REVIEWS_PER_REQUEST,
            'cursor': cursor
        }

        try:
            async with session.get(f"{API_ENDPOINT_URL}{app_id}", params=params) as response:
                if response.status != 200:
                    logging.error(f"[AppID-{app_id}] Ошибка HTTP: {response.status}")
                    break

                data = await response.json()

                if data.get('success') != 1 or not data.get('reviews'):
                    logging.info(f"[AppID-{app_id}] Отзывы закончились или запрос не удался.")
                    break

                reviews = data['reviews']
                rows_to_write = []
                for review in reviews:

                    clean_text = review.get('review', '').strip().replace("\n", " ").replace("\r", " ")
                    if not clean_text:

                        continue

                    rows_to_write.append({
                        'app_id': app_id,
                        'review_text': clean_text,
                        'hours_played': review.get('author', {}).get('playtime_at_review', 0),
                        'voted_up': review.get('voted_up', None)
                    })

                if rows_to_write:
                    csv_writer.writerows(rows_to_write)

                reviews_collected += len(reviews)
                logging.info(f"[AppID-{app_id}] Собрано {reviews_collected}/{MAX_REVIEWS_PER_APP} отзывов.")

                cursor = data.get('cursor')
                if not cursor or len(reviews) < REVIEWS_PER_REQUEST:
                    logging.info(f"[AppID-{app_id}] Достигнут конец списка отзывов.")
                    break

                await asyncio.sleep(1)

        except aiohttp.ClientError as e:
            logging.error(f"[AppID-{app_id}] Ошибка сети: {e}. Повторная попытка через 10 секунд.")
            await asyncio.sleep(10)
            continue
        except Exception as e:
            logging.error(f"[AppID-{app_id}] Произошла непредвиденная ошибка: {e}")
            break

    logging.info(f"[AppID-{app_id}] Сбор завершен. Всего собрано: {reviews_collected} отзывов.")

async def main():
    start_time = time.time()
    logging.info("--- Начало работы оптимизированного скрипта ---")

    with open(OUTPUT_FILENAME, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['app_id', 'review_text', 'hours_played', 'voted_up']
        csv_writer = csv.DictWriter(f, fieldnames=fieldnames)
        csv_writer.writeheader()

        async with aiohttp.ClientSession() as session:
            tasks = [fetch_and_write_reviews(session, app_id, csv_writer) for app_id in APP_IDS]
            await asyncio.gather(*tasks)

    end_time = time.time()
    logging.info(f"--- Скрипт завершил работу за {end_time - start_time:.2f} секунд ---")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("\nРабота скрипта прервана пользователем.")