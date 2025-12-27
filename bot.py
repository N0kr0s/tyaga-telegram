import logging
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo
)
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters
)

import os
from dotenv import load_dotenv
from game_server_client import GameServerClient

# Настройки логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

load_dotenv()

BOT_TOKEN = os.getenv('TELEGRAM_TOKEN')
if not BOT_TOKEN:
    raise ValueError("❌ TELEGRAM_TOKEN не найден в .env файле!")

STATS_CHAT_ID = os.getenv('STATS_CHAT_ID')

# Инициализируем клиент сервера
game_client = GameServerClient()

# Словарь для отслеживания уже обработанных закреплённых сообщений
pinned_messages_processed = {}


# ==================== ФУНКЦИИ КНОПОК ====================

def get_game_button():
    """Кнопка для открытия игры в приватном чате"""
    return ReplyKeyboardMarkup.from_button(
        KeyboardButton(
            text="🎮 Открыть игру",
            web_app=WebAppInfo(
                url="https://n0kr0s.github.io/tyaga-game/"
            ),
        ),
    )


def get_game_link_button():
    """Кнопка для группового чата"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            text="🎮 Начать игру",
            url="https://t.me/tyaga_game_bot?startapp=param"
        )],
        [InlineKeyboardButton(
            text="💬 Написать боту",
            url="https://t.me/tyaga_game_bot"
        )]
    ])


# ==================== КОМАНДЫ ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /start с кнопкой открытия игры"""
    user_id = update.message.from_user.id
    logger.info(f"👤 Telegram ID: {user_id}")

    await update.message.reply_text(
        "🎮 Добро пожаловать в Tyaga Game!\n\n"
        "Нажми на кнопку ниже, чтобы начать играть:",
        reply_markup=get_game_button()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /help"""
    help_text = (
        "📖 *Справка по боту:*\n\n"
        "/start - Начать игру 🎮\n"
        "/rating - Топ 10 игроков по рейтингу 🏆\n"
        "/stats [ник] - Статистика игрока 👤\n"
        "/about - О проекте ℹ️\n"
        "/help - Эта справка 📖\n\n"
        "*Примеры:*\n"
        "/stats user\n"
        "/stats player1"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /about"""
    about_text = (
        "ℹ️ *Tyaga Game*\n\n"
        "Уютная аркада про Яна, который кушает клубнички и страдает "
        "от одноразок «Waka» 😤\n\n"
        "Лови, уворачивайся, открывай скины, ломай рекорды!\n\n"
        "Разработано с ❤️\n\n"
        "Нажми /start чтобы начать"
    )
    await update.message.reply_text(about_text, parse_mode="Markdown")


async def rating_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /rating - Топ игроков"""
    try:
        # Отправляем статус загрузки
        status_msg = await update.message.reply_text("⏳ Загружаю рейтинг...")

        # Получаем рейтинг
        leaderboard = await game_client.get_leaderboard(limit=10)

        if leaderboard:
            # Удаляем статус и отправляем рейтинг
            await status_msg.delete()
            await update.message.reply_text(
                leaderboard,
                parse_mode="Markdown"
            )
        else:
            await status_msg.edit_text(
                "❌ Ошибка при загрузке рейтинга. Попробуй позже."
            )
    except Exception as e:
        logger.error(f"❌ Ошибка в /rating: {e}")
        await update.message.reply_text(
            "❌ Произошла ошибка при загрузке рейтинга."
        )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /stats - Статистика игрока"""
    try:
        # Получаем ник игрока из аргументов команды
        if not context.args:
            await update.message.reply_text(
                "❌ Используй: /stats [ник]\n\n"
                "Примеры:\n"
                "/stats nokros2\n"
                "/stats волхв_нокрос"
            )
            return

        username = " ".join(context.args)

        # Отправляем статус загрузки
        status_msg = await update.message.reply_text(f"⏳ Загружаю статистику для {username}...")

        # Получаем статистику
        stats = await game_client.get_player_stats(username)

        if stats:
            # Удаляем статус и отправляем статистику
            await status_msg.delete()
            await update.message.reply_text(
                stats,
                parse_mode="Markdown"
            )
        else:
            await status_msg.edit_text(
                f"❌ Игрок '{username}' не найден."
            )
    except Exception as e:
        logger.error(f"❌ Ошибка в /stats: {e}")
        await update.message.reply_text(
            "❌ Произошла ошибка при загрузке статистики."
        )


# ==================== АВТОМАТИЧЕСКАЯ СТАТИСТИКА ====================

async def send_automatic_stats(context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Отправляет статистику рейтинга каждые 2 часа в указанный чат
    """
    try:
        if not STATS_CHAT_ID:
            logger.warning("⚠️ STATS_CHAT_ID не установлен в .env")
            return

        # Получаем рейтинг
        leaderboard = await game_client.get_leaderboard(limit=10)

        if leaderboard:
            logger.info(f"📊 Отправляю статистику в чат {STATS_CHAT_ID}")
            await context.bot.send_message(
                int(STATS_CHAT_ID),
                leaderboard,
                parse_mode="Markdown"
            )
        else:
            logger.error("❌ Ошибка при загрузке рейтинга для автоматической отправки")

    except Exception as e:
        logger.error(f"❌ Ошибка в функции отправки автоматической статистики: {e}")


async def check_pinned_messages(context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Периодическая проверка закреплённых сообщений в чате
    Запускается каждые 10 секунд
    """
    global pinned_messages_processed

    try:
        # ID чата комментариев Tyaga game (замени на свой)
        chat_ids_to_check = [-1003407091490]

        for chat_id in chat_ids_to_check:
            try:
                # Получаем информацию о чате
                chat = await context.bot.get_chat(chat_id)

                # Проверяем есть ли закреплённое сообщение
                if chat.pinned_message:
                    pinned_msg_id = chat.pinned_message.message_id

                    # Если это новое закреплённое сообщение (которое мы ещё не обработали)
                    if chat_id not in pinned_messages_processed or \
                            pinned_messages_processed[chat_id] != pinned_msg_id:
                        logger.info(
                            f"✅ Обнаружено закреплённое сообщение в чате {chat_id} "
                            f"(ID: {pinned_msg_id})"
                        )

                        # Отправляем приглашение поиграть в ответ на закреплённое сообщение
                        await context.bot.send_message(
                            chat_id=chat_id,
                            text=(
                                "🎮 *Приглашаем поиграть в Tyaga Game!*\n\n"
                                "Уютная аркада про Яна, который кушает клубнички и страдает "
                                "от одноразок «Waka» из его же вейпшопа 😤\n\n"
                                "Лови, уворачивайся, открывай скины, ломай рекорды! "
                                "Добро пожаловать в тягу. 🍓💨"
                            ),
                            reply_to_message_id=pinned_msg_id,
                            reply_markup=get_game_link_button(),
                            parse_mode="Markdown"
                        )

                        # Запоминаем, что мы уже обработали это сообщение
                        pinned_messages_processed[chat_id] = pinned_msg_id

            except Exception as e:
                logger.error(f"❌ Ошибка при проверке чата {chat_id}: {e}")

    except Exception as e:
        logger.error(f"❌ Ошибка в функции проверки закреплённых сообщений: {e}")


async def handle_any_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обработчик для отслеживания ID чатов комментариев
    Помогает определить, какой ID чата использовать
    """
    if update.message:
        chat_id = update.message.chat.id
        chat_title = update.message.chat.title or "Приватный чат"
        chat_type = update.message.chat.type

        logger.info(f"📨 Сообщение в {chat_type}: {chat_title} (ID: {chat_id})")


def main() -> None:
    """Запуск бота"""
    # Создаём приложение с токеном
    application = Application.builder().token(BOT_TOKEN).build()

    # Команды
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("about", about_command))
    application.add_handler(CommandHandler("rating", rating_command))
    application.add_handler(CommandHandler("stats", stats_command))

    # Обработчик сообщений для логирования ID чатов
    application.add_handler(
        MessageHandler(filters.ALL, handle_any_message)
    )

    # Добавляем фоновую работу
    if application.job_queue:
        # Проверка закреплённых сообщений каждые 10 секунд
        application.job_queue.run_repeating(
            check_pinned_messages,
            interval=10.0,
            first=2.0
        )
        logger.info("✅ Проверка закреплённых сообщений активирована (каждые 10 сек)")

        # Отправка статистики каждые 2 часа
        application.job_queue.run_repeating(
            send_automatic_stats,
            interval=7200.0,  # 2 часа = 7200 секунд
            first=10.0  # Первый запуск через 10 секунд после старта
        )
        logger.info("✅ Автоматическая статистика активирована (каждые 2 часа)")
    else:
        logger.warning("⚠️ Job Queue не инициализирован")

    # Запускаем бота
    logger.info("🤖 Бот запущен!")
    logger.info("📊 Команды: /start, /rating, /stats, /about, /help")
    logger.info("✅ Готов к работе в групповых чатах и личных сообщениях")
    if STATS_CHAT_ID:
        logger.info(f"📈 Автоматическая статистика будет отправляться в чат: {STATS_CHAT_ID}")
    else:
        logger.warning("⚠️ STATS_CHAT_ID не установлен - автоматическая отправка отключена")

    # Запускаем с поддержкой всех типов обновлений
    application.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
