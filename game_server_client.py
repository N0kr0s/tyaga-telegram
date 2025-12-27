import requests
from typing import List, Dict, Optional
import logging

import os
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# ==================== КОНСТАНТЫ ====================
SERVER_URL = os.getenv('SERVER_URL')


class GameServerClient:
    """Полнофункциональный клиент для подключения к game-серверу"""

    def __init__(self, server_url: str = SERVER_URL):
        """
        Args:
            server_url: URL сервера (по умолчанию Railway)
        """
        self.server_url = server_url
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json"
        })

    # ==================== ПРОВЕРКА И ЗДОРОВЬЕ ====================

    async def health_check(self) -> bool:
        """Проверка доступности сервера"""
        try:
            response = self.session.get(f"{self.server_url}/api/health")
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ Сервер доступен: {data.get('status')}")
                return True
            return False
        except requests.exceptions.ConnectionError:
            logger.error("❌ Ошибка подключения к серверу")
            return False
        except Exception as e:
            logger.error(f"❌ Ошибка проверки здоровья: {e}")
            return False

    # ==================== РЕГИСТРАЦИЯ И ВХОД ====================

    async def register(self, username: str, password: str) -> bool:
        """Регистрация нового пользователя"""
        try:
            data = {"username": username, "password": password}
            response = self.session.post(f"{self.server_url}/register", json=data)
            if response.status_code == 200:
                logger.info(f"✅ Регистрация успешна: {username}")
                return True
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка регистрации: {error}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка регистрации: {e}")
            return False

    async def login(self, username: str, password: str) -> Optional[Dict]:
        """Вход в аккаунт"""
        try:
            data = {"username": username, "password": password}
            response = self.session.post(f"{self.server_url}/login", json=data)
            if response.status_code == 200:
                logger.info(f"✅ Успешный вход: {username}")
                return response.json()
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка входа: {error}")
                return None
        except Exception as e:
            logger.error(f"❌ Ошибка входа: {e}")
            return None

    # ==================== СОХРАНЕНИЕ И ЗАГРУЗКА ====================

    async def save_game(self, username: str, total_score: int,
                        current_skin: int, players_skins: List[int]) -> bool:
        """Сохранение прогресса игры"""
        try:
            data = {
                "username": username,
                "total_score": total_score,
                "current_skin": current_skin,
                "players_skins": players_skins
            }
            response = self.session.post(f"{self.server_url}/save", json=data)
            if response.status_code == 200:
                logger.info(f"✅ Прогресс сохранён: {username}")
                return True
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка сохранения: {error}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения: {e}")
            return False

    async def load_game(self, username: str) -> Optional[Dict]:
        """Загрузка прогресса игры"""
        try:
            response = self.session.get(f"{self.server_url}/load/{username}")
            if response.status_code == 200:
                data = response.json()
                game_data = data.get('gameData', {})
                logger.info(f"✅ Прогресс загружен: {username}")
                return game_data
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка загрузки: {error}")
                return None
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки: {e}")
            return None

    # ==================== ПОЛУЧЕНИЕ ДАННЫХ ====================

    async def get_all_players(self) -> Optional[List[Dict]]:
        """Получает список ВСЕХ игроков и их сохранений"""
        try:
            response = self.session.get(f"{self.server_url}/api/players")
            if response.status_code == 200:
                data = response.json()
                players = data.get('players', [])
                count = data.get('count', 0)
                logger.info(f"✅ Получено {count} игроков")
                return players
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка получения игроков: {error}")
                return None
        except Exception as e:
            logger.error(f"❌ Ошибка получения игроков: {e}")
            return None

    async def get_player_by_username(self, username: str) -> Optional[Dict]:
        """Получает данные конкретного игрока"""
        try:
            response = self.session.get(f"{self.server_url}/api/player/{username}")
            if response.status_code == 200:
                data = response.json()
                game_data = data.get('gameData', {})
                logger.info(f"✅ Данные игрока '{username}' получены")
                return game_data
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Игрок не найден: {error}")
                return None
        except Exception as e:
            logger.error(f"❌ Ошибка получения игрока: {e}")
            return None

    # ==================== УДАЛЕНИЕ ДАННЫХ ====================

    async def delete_save(self, username: str) -> bool:
        """Удалить ТОЛЬКО сохранение игры (аккаунт остаётся)"""
        try:
            response = self.session.delete(f"{self.server_url}/delete-save/{username}")
            if response.status_code == 200:
                logger.info(f"✅ Сохранение удалено: {username}")
                return True
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка удаления сохранения: {error}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка удаления сохранения: {e}")
            return False

    async def delete_account(self, username: str) -> bool:
        """Удалить ПОЛНОСТЬЮ аккаунт (без проверки пароля)"""
        try:
            response = self.session.delete(f"{self.server_url}/delete-account/{username}")
            if response.status_code == 200:
                logger.info(f"✅ Аккаунт удалён: {username}")
                return True
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка удаления аккаунта: {error}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка удаления аккаунта: {e}")
            return False

    async def delete_account_secure(self, username: str, password: str) -> bool:
        """Удалить аккаунт С ПРОВЕРКОЙ ПАРОЛЯ (безопаснее)"""
        try:
            data = {"username": username, "password": password}
            response = self.session.delete(f"{self.server_url}/delete-account-secure", json=data)
            if response.status_code == 200:
                logger.info(f"✅ Аккаунт безопасно удалён: {username}")
                return True
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка удаления аккаунта: {error}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка удаления аккаунта: {e}")
            return False

    # ==================== СБРОС И ИЗМЕНЕНИЕ ====================

    async def reset_progress(self, username: str) -> Optional[Dict]:
        """Сбросить прогресс игры (аккаунт остаётся)"""
        try:
            response = self.session.post(f"{self.server_url}/reset-progress/{username}")
            if response.status_code == 200:
                data = response.json()
                game_data = data.get('gameData', {})
                logger.info(f"✅ Прогресс сброшен: {username}")
                return game_data
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка сброса: {error}")
                return None
        except Exception as e:
            logger.error(f"❌ Ошибка сброса: {e}")
            return None

    async def change_password(self, username: str, old_password: str, new_password: str) -> bool:
        """Изменить пароль"""
        try:
            data = {
                "username": username,
                "old_password": old_password,
                "new_password": new_password
            }
            response = self.session.post(f"{self.server_url}/change-password", json=data)
            if response.status_code == 200:
                logger.info(f"✅ Пароль изменён: {username}")
                return True
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка смены пароля: {error}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка смены пароля: {e}")
            return False

    async def admin_reset_password(self, username: str, new_password: str) -> bool:
        """АДМИН: Сброс пароля для пользователя без проверки старого пароля"""
        try:
            data = {"new_password": new_password}
            response = self.session.post(
                f"{self.server_url}/admin/reset-password/{username}",
                json=data
            )
            if response.status_code == 200:
                logger.info(f"✅ Пароль сброшен для '{username}'")
                return True
            else:
                error = response.json().get('error', 'Unknown error')
                logger.warning(f"❌ Ошибка сброса пароля: {error}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка сброса пароля: {e}")
            return False

    # ==================== РЕЙТИНГИ ====================

    async def get_leaderboard(self, limit: int = 10) -> Optional[str]:
        """
        Получает топ игроков по рейтингу (очки + скины)
        Формула рейтинга: очки + (количество скинов * 100)
        """
        try:
            players = await self.get_all_players()
            if not players:
                return "❌ Нет игроков для отображения"

            # Рассчитаем рейтинг для каждого игрока
            leaderboard = []
            for player in players:
                username = player.get('username', 'Unknown')
                total_score = player.get('total_score', 0)
                num_skins = len(player.get('players_skins', []))

                # Формула рейтинга: очки + (скины * 100)
                rating = total_score + (num_skins * 100)

                leaderboard.append({
                    'username': username,
                    'score': total_score,
                    'skins': num_skins,
                    'rating': rating
                })

            # Сортируем по рейтингу в убывающем порядке
            leaderboard.sort(key=lambda x: x['rating'], reverse=True)

            # Формируем текст для Телеграма
            text = "🏆 *ТОП ИГРОКИ TYAGA GAME*\n\n"
            text += "Рейтинг = Очки + (Скины × 100)\n"
            text += "=" * 40 + "\n\n"

            for idx, player in enumerate(leaderboard[:limit], 1):
                emoji = "🥇" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else f"{idx}️⃣ "
                text += f"{emoji} *{player['username']}*\n"
                text += f"   🎯 Очки: {player['score']}\n"
                text += f"   🎨 Скины: {player['skins']}\n"
                text += f"   ⭐ Рейтинг: {player['rating']}\n\n"

            logger.info(f"✅ Рейтинг составлен для {len(leaderboard)} игроков")
            return text

        except Exception as e:
            logger.error(f"❌ Ошибка получения рейтинга: {e}")
            return None

    async def get_player_stats(self, username: str) -> Optional[str]:
        """Получает статистику конкретного игрока"""
        try:
            player = await self.get_player_by_username(username)
            if not player:
                return None

            total_score = player.get('total_score', 0)
            current_skin = player.get('current_skin', 0)
            num_skins = len(player.get('players_skins', []))
            rating = total_score + (num_skins * 100)

            text = f"👤 *Статистика игрока: {username}*\n\n"
            text += f"🎯 Очки: {total_score}\n"
            text += f"🎨 Текущий скин: {current_skin}\n"
            text += f"🎁 Разблокировано скинов: {num_skins}\n"
            text += f"⭐ Рейтинг: {rating}\n"

            if 'updated_at' in player:
                text += f"📅 Обновлено: {player['updated_at']}\n"

            return text

        except Exception as e:
            logger.error(f"❌ Ошибка получения статистики: {e}")
            return None
