import random
import string
import time
import uuid
from datetime import datetime, timedelta
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


def generate_unique_string():
    # Получаем текущее время в микросекундах
    timestamp = int(time.time() * 1000000)

    # Генерируем случайную строку
    random_chars = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))

    # Комбинируем timestamp и случайные символы
    unique_string = f"{timestamp:x}{random_chars}"[:16]

    return unique_string


class ClientRead(BaseModel):
    id: Annotated[UUID, Field(description='Unique identifier for the client')]
    inbound_id: Annotated[int, Field(description='Inbound ID')]
    flow: Annotated[str | None, Field(default=None, description='Flow type')]
    email: Annotated[str, Field(description='Login')]
    limitIp: Annotated[int | None, Field(default=0, description='Limit IP count')]
    totalGB: Annotated[int | None, Field(default=0, description='Total GB limit')]
    expiryTime: Annotated[datetime | None, Field(description='Expiry datetime', default=None)]
    enable: Annotated[bool, Field(default=None)]
    tgId: Annotated[int | None, Field(default=None)]
    subId: Annotated[str, Field(default=None)]
    comment: Annotated[str | None, Field(default=None)]
    reset: Annotated[datetime | None, Field(default=None)]
    link: Annotated[str, Field(description='Link')]

    @field_validator('comment', 'tgId', 'flow', mode='before')
    @classmethod
    def validate_str_fields(cls, v):
        """Преобразует '' в None для str полей"""
        if v == "":
            return None
        return v

    @field_validator('totalGB', 'limitIp', mode='before')
    @classmethod
    def validate_int_fields(cls, v):
        """Преобразует '' в None для str полей"""
        if v == 0:
            return None
        return v

    @field_validator('expiryTime', 'reset', mode='before')
    @classmethod
    def validate_timestamp_fields(cls, v):
        """Преобразует 0 в None для timestamp полей"""
        if v == 0 or v == '0':
            return None
        return v

    @field_validator('expiryTime', 'reset', mode='before')
    @classmethod
    def validate_datetime_fields(cls, v):
        """Преобразует timestamp в datetime"""
        if isinstance(v, (int, float)) and v > 0:
            try:
                # Если timestamp в миллисекундах
                if v > 1000000000000:  # ~2001 год в миллисекундах
                    return datetime.fromtimestamp(v / 1000)
                else:  # timestamp в секундах
                    return datetime.fromtimestamp(v)
            except (ValueError, OSError):
                return None
        return v


class ClientCreate(BaseModel):
    inbound_id: Annotated[int | None, Field(description='Inbound ID', default=None)]
    flow: Annotated[str | None, Field(default=None, description='Flow type')]
    email: Annotated[str, Field(description='Login')]
    limitIp: Annotated[int | None, Field(default=None, description='Limit IP count')]
    totalGB: Annotated[int | None, Field(default=None, description='Total GB limit')]
    expiryTime: Annotated[datetime, Field(description='Expiry datetime', default=(datetime.now() + timedelta(days=7)))]
    enable: Annotated[bool, Field(default=True)]
    tgId: Annotated[int | None, Field(default=None)]
    subId: Annotated[str, Field(default_factory=generate_unique_string, description='Subscription ID')]
    comment: Annotated[str | None, Field(default=None)]
    reset: Annotated[datetime | None, Field(default=None)]

    def to_client_data(self) -> dict:
        """Преобразует в целевой формат"""
        return {
            "id": str(uuid.uuid4()),
            "flow": self.flow or "",
            "email": self.email,
            "limitIp": self.limitIp or 0,
            "totalGB": self.totalGB or 0,
            "expiryTime": int(self.expiryTime.timestamp() * 1000),
            "enable": self.enable,
            "tgId": self.tgId or 0,
            "subId": self.subId,
            "comment": self.comment or "",
            "reset": int(self.reset.timestamp() * 1000) if self.reset else 0
        }


class ClientUpdate(BaseModel):
    id: Annotated[UUID, Field(description='Unique identifier for the client')]
    inbound_id: Annotated[int, Field(description='Inbound ID')]
    flow: Annotated[str | None, Field(default=None, description='Flow type')]
    email: Annotated[str | None, Field(description='Login')]
    limitIp: Annotated[int | None, Field(default=0, description='Limit IP count')]
    totalGB: Annotated[int | None, Field(default=0, description='Total GB limit')]
    expiryTime: Annotated[datetime | None, Field(description='Expiry datetime', default=None)]
    enable: Annotated[bool | None, Field(default=None)]
    tgId: Annotated[str | None, Field(default=None)]
    subId: Annotated[str | None, Field(default=None)]
    comment: Annotated[str | None, Field(default='')]
    reset: Annotated[datetime | None, Field(default=None)]

    def to_client_data(self) -> dict:
        """Преобразует в целевой формат"""
        return {
            "id": str(self.id),
            "flow": self.flow or "xtls-rprx-vision",
            "email": self.email,
            "limitIp": self.limitIp or 0,
            "totalGB": self.totalGB or 0,
            "expiryTime": int(self.expiryTime.timestamp() * 1000) if self.expiryTime else 0,
            "enable": self.enable if self.enable is not None else True,
            "tgId": self.tgId or "",
            "subId": self.subId or "",
            "comment": self.comment or "",
            "reset": int(self.reset.timestamp() * 1000) if self.reset else 0
        }


class ClientStats(BaseModel):
    id: Annotated[int, Field(description="Int ID соединения")]
    inboundId: Annotated[int, Field(description="ID входящего соединения")]
    enable: Annotated[bool, Field(description="Включено ли соединение")]
    email: Annotated[str, Field(description="Логин пользователя")]
    uuid: Annotated[str, Field(description="UUID пользователя")]
    subId: Annotated[str, Field(description="ID подписки")]
    up: Annotated[int, Field(description="Объем выгруженных данных")]
    down: Annotated[int, Field(description="Объем загруженных данных")]
    allTime: Annotated[int, Field(description="Общий объём данных")]
    expiryTime: Annotated[datetime | None, Field(description="Время истечения подписки")]
    total: Annotated[int, Field(description="Ограничение на объём данных")]
    lastOnline: Annotated[datetime | None, Field(description="Время последнего онлайн-статуса")]
    reset: Annotated[datetime | None, Field(description="Дата сброса статистики")]

    @field_validator('expiryTime', 'reset', 'lastOnline', mode='before')
    @classmethod
    def validate_timestamp_fields(cls, v):
        """Преобразует 0 в None для timestamp полей"""
        if v == 0 or v == '0':
            return None
        return v

    @field_validator('expiryTime', 'reset', 'lastOnline', mode='before')
    @classmethod
    def validate_datetime_fields(cls, v):
        """Преобразует timestamp в datetime"""
        if isinstance(v, (int, float)) and v > 0:
            try:
                # Если timestamp в миллисекундах
                if v > 1000000000000:  # ~2001 год в миллисекундах
                    return datetime.fromtimestamp(v / 1000)
                else:  # timestamp в секундах
                    return datetime.fromtimestamp(v)
            except (ValueError, OSError):
                return None
        return v