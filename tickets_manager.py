import json
import os
from datetime import datetime
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

TICKETS_FILE = "tickets.json"


class TicketsManager:
    """Менеджер для управления тикетами восстановления пароля"""

    def __init__(self):
        """Инициализация менеджера тикетов"""
        self.tickets_file = TICKETS_FILE
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Убедиться что файл с тикетами существует"""
        if not os.path.exists(self.tickets_file):
            with open(self.tickets_file, 'w', encoding='utf-8') as f:
                json.dump({"tickets": [], "ticket_counter": 0}, f, ensure_ascii=False, indent=2)
            logger.info("✅ Создан файл tickets.json")

    def _load_tickets(self) -> Dict:
        """Загрузить все тикеты"""
        try:
            with open(self.tickets_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки тикетов: {e}")
            return {"tickets": [], "ticket_counter": 0}

    def _save_tickets(self, data: Dict):
        """Сохранить тикеты"""
        try:
            with open(self.tickets_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения тикетов: {e}")

    def create_ticket(self, user_id: int, username: str, chat_id: int) -> Dict:
        """Создать новый тикет"""
        try:
            data = self._load_tickets()

            ticket_id = data["ticket_counter"] + 1
            data["ticket_counter"] = ticket_id

            ticket = {
                "ticket_id": ticket_id,
                "user_id": user_id,
                "username": username,
                "chat_id": chat_id,
                "status": "open",  # open, resolved
                "created_at": datetime.now().isoformat(),
                "resolved_at": None,
                "new_password": None,
                "messages": []
            }

            data["tickets"].append(ticket)
            self._save_tickets(data)

            logger.info(f"✅ Создан тикет #{ticket_id} для {username}")
            return ticket

        except Exception as e:
            logger.error(f"❌ Ошибка создания тикета: {e}")
            return {}

    def get_ticket(self, ticket_id: int) -> Optional[Dict]:
        """Получить тикет по ID"""
        try:
            data = self._load_tickets()
            for ticket in data["tickets"]:
                if ticket["ticket_id"] == ticket_id:
                    return ticket
            return None
        except Exception as e:
            logger.error(f"❌ Ошибка получения тикета: {e}")
            return None

    def get_ticket_by_user_id(self, user_id: int) -> Optional[Dict]:
        """Получить открытый тикет пользователя"""
        try:
            data = self._load_tickets()
            for ticket in data["tickets"]:
                if ticket["user_id"] == user_id and ticket["status"] == "open":
                    return ticket
            return None
        except Exception as e:
            logger.error(f"❌ Ошибка получения тикета: {e}")
            return None

    def get_all_open_tickets(self) -> List[Dict]:
        """Получить все открытые тикеты"""
        try:
            data = self._load_tickets()
            return [t for t in data["tickets"] if t["status"] == "open"]
        except Exception as e:
            logger.error(f"❌ Ошибка получения тикетов: {e}")
            return []

    def add_message_to_ticket(self, ticket_id: int, user_type: str, user_name: str, message: str):
        """Добавить сообщение в тикет (user_type: 'user' или 'admin')"""
        try:
            data = self._load_tickets()

            for ticket in data["tickets"]:
                if ticket["ticket_id"] == ticket_id:
                    ticket["messages"].append({
                        "timestamp": datetime.now().isoformat(),
                        "user_type": user_type,
                        "user_name": user_name,
                        "message": message
                    })
                    self._save_tickets(data)
                    logger.info(f"✅ Сообщение добавлено в тикет #{ticket_id}")
                    return True

            return False

        except Exception as e:
            logger.error(f"❌ Ошибка добавления сообщения: {e}")
            return False

    def set_new_password(self, ticket_id: int, new_password: str) -> bool:
        """Установить новый пароль для тикета"""
        try:
            data = self._load_tickets()

            for ticket in data["tickets"]:
                if ticket["ticket_id"] == ticket_id:
                    ticket["new_password"] = new_password
                    self._save_tickets(data)
                    logger.info(f"✅ Новый пароль установлен для тикета #{ticket_id}")
                    return True

            return False

        except Exception as e:
            logger.error(f"❌ Ошибка установки пароля: {e}")
            return False

    def resolve_ticket(self, ticket_id: int) -> bool:
        """Закрыть тикет (отметить как решённый)"""
        try:
            data = self._load_tickets()

            for ticket in data["tickets"]:
                if ticket["ticket_id"] == ticket_id:
                    ticket["status"] = "resolved"
                    ticket["resolved_at"] = datetime.now().isoformat()
                    self._save_tickets(data)
                    logger.info(f"✅ Тикет #{ticket_id} решён")
                    return True

            return False

        except Exception as e:
            logger.error(f"❌ Ошибка закрытия тикета: {e}")
            return False

    def get_tickets_summary(self) -> str:
        """Получить сводку по тикетам"""
        try:
            open_tickets = self.get_all_open_tickets()

            if not open_tickets:
                return "📭 Нет открытых тикетов"

            text = f"🎟️ *ОТКРЫТЫЕ ТИКЕТЫ ({len(open_tickets)})*\n\n"

            for ticket in open_tickets:
                text += f"*Тикет #{ticket['ticket_id']}*\n"
                text += f"👤 Пользователь: {ticket['username']}\n"
                text += f"⏰ Создан: {ticket['created_at'][:16]}\n"
                text += f"💬 Сообщений: {len(ticket['messages'])}\n"
                text += f"🔐 Пароль установлен: {'✅ Да' if ticket['new_password'] else '❌ Нет'}\n\n"

            return text

        except Exception as e:
            logger.error(f"❌ Ошибка получения сводки: {e}")
            return "❌ Ошибка при получении сводки"

    def get_ticket_history(self, ticket_id: int) -> str:
        """Получить историю сообщений в тикете"""
        try:
            ticket = self.get_ticket(ticket_id)
            if not ticket:
                return "❌ Тикет не найден"

            text = f"🎟️ *Тикет #{ticket_id}*\n"
            text += f"👤 {ticket['username']}\n"
            text += f"📊 Статус: {'🔴 Открыт' if ticket['status'] == 'open' else '🟢 Решён'}\n"
            text += f"🔐 Пароль: {'✅ Установлен' if ticket['new_password'] else '❌ Не установлен'}\n\n"
            text += "=" * 40 + "\n\n"

            if not ticket["messages"]:
                text += "📭 Нет сообщений\n"
            else:
                for msg in ticket["messages"]:
                    user_type = "🔵 Пользователь" if msg["user_type"] == "user" else "🔴 Администратор"
                    text += f"{user_type}: {msg['user_name']}\n"
                    text += f"⏰ {msg['timestamp'][:16]}\n"
                    text += f"💬 {msg['message']}\n\n"

            return text

        except Exception as e:
            logger.error(f"❌ Ошибка получения истории: {e}")
            return "❌ Ошибка при получении истории"
