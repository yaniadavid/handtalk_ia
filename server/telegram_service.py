"""
=============================================================
  HandTalk AI - Servicio de Telegram
=============================================================

Envia mensajes a un chat de Telegram via Bot API.

Configuracion necesaria en .env:
  TELEGRAM_BOT_TOKEN = token del bot (obtenido con @BotFather)
  TELEGRAM_CHAT_ID   = ID del chat o grupo destino

Para obtener el chat_id de un usuario:
  1. Envia un mensaje al bot
  2. GET https://api.telegram.org/bot<TOKEN>/getUpdates
  3. El chat_id aparece en result[].message.chat.id
=============================================================
"""

import httpx
from typing import Optional
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, TELEGRAM_MOCK_MODE


class TelegramService:
    """Servicio para enviar mensajes via Telegram Bot API."""

    _BASE_URL = "https://api.telegram.org/bot{token}/{method}"

    def __init__(
        self,
        token: str = TELEGRAM_BOT_TOKEN,
        chat_id: str = TELEGRAM_CHAT_ID,
        mock_mode: bool = TELEGRAM_MOCK_MODE,
    ):
        self.token = token
        self.chat_id = chat_id
        self.mock_mode = mock_mode

    @property
    def is_configured(self) -> bool:
        if self.mock_mode:
            return True
        return bool(self.token and self.chat_id)

    def _url(self, method: str) -> str:
        return self._BASE_URL.format(token=self.token, method=method)

    async def send_message(
        self,
        text: str,
        chat_id: Optional[str] = None,
        parse_mode: str = "HTML",
    ) -> dict:
        """
        Envia un mensaje de texto al chat configurado.

        Args:
            text:       Texto del mensaje (soporta HTML si parse_mode='HTML').
            chat_id:    Override del chat destino. Si es None usa TELEGRAM_CHAT_ID.
            parse_mode: 'HTML', 'Markdown' o None.

        Returns:
            Respuesta JSON de la API de Telegram.

        Raises:
            ValueError:  Si el bot no esta configurado.
            httpx.HTTPStatusError: Si la API de Telegram retorna error.
        """
        target = chat_id or self.chat_id

        if self.mock_mode:
            # Modo mock para pruebas end-to-end sin dependencia externa.
            return {
                "ok": True,
                "result": {
                    "message_id": 1,
                    "chat": {"id": target or "mock-chat", "type": "private"},
                    "text": text,
                    "date": 0,
                },
                "mock": True,
            }

        if not self.is_configured:
            raise ValueError(
                "Bot de Telegram no configurado. "
                "Establece TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID en .env"
            )

        payload = {"chat_id": target, "text": text}
        if parse_mode:
            payload["parse_mode"] = parse_mode

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(self._url("sendMessage"), json=payload)
            response.raise_for_status()
            return response.json()

    async def get_bot_info(self) -> dict:
        """
        Verifica la conexion y retorna informacion del bot.

        Returns:
            Respuesta JSON de getMe, o dict con error si no esta configurado.
        """
        if self.mock_mode:
            return {
                "ok": True,
                "result": {
                    "id": 0,
                    "is_bot": True,
                    "first_name": "Mock HandTalk Bot",
                    "username": "mock_handtalk_bot",
                },
                "mock": True,
            }

        if not self.is_configured:
            return {"ok": False, "error": "Bot no configurado (token o chat_id vacios)"}

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(self._url("getMe"))
            return response.json()

    async def get_updates(self, limit: int = 10) -> dict:
        """
        Obtiene los ultimos updates del bot (util para encontrar chat_id).

        Args:
            limit: Cantidad maxima de updates a retornar.

        Returns:
            Lista de updates recientes.
        """
        if not self.token:
            return {"ok": False, "error": "Token no configurado"}

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                self._url("getUpdates"),
                params={"limit": limit},
            )
            return response.json()


# Instancia global del servicio
telegram = TelegramService()
