import functools
import json
import random
import string
import time
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional

import aiohttp
from fastapi import HTTPException

from schemas import ClientUpdate, ClientCreate, ClientRead, ClientStats
from xray_utils import generate_vless_link_from_config


def auth_required(func):
    """Асинхронный декоратор для проверки куки перед вызовом метода."""

    @functools.wraps(func)
    async def wrapper(self, *args, **kwargs):
        await self._validate()
        return await func(self, *args, **kwargs)

    return wrapper


def generate_unique_string() -> str:
    """Генерирует уникальную строку"""
    timestamp = int(time.time() * 1000000)
    random_chars = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"{timestamp:x}{random_chars}"[:16]


class Portal:
    def __init__(self, domain: str, username: str, password: str, base_url: str | None = None):
        self.domain = domain
        if not base_url:  # Если не указан base_url, используем значение по умолчанию.
            self.base_url = f"{self.domain}:2053/"
        else:
            self.base_url = base_url
        self.username = username
        self.password = password
        self.client = aiohttp.ClientSession(base_url=self.base_url)

    async def _login(self) -> Optional[Dict]:
        """Выполняет авторизацию"""
        url = "login"
        payload = {"username": self.username, "password": self.password}
        async with self.client.post(url, json=payload) as response:
            return await response.json() if response.status == 200 else None

    async def _validate(self):
        """Проверяет и обновляет авторизацию"""
        cookie_jar = self.client.cookie_jar.filter_cookies(self.domain)
        if "3x-ui" not in cookie_jar:
            return await self._login()

        c = cookie_jar["3x-ui"]
        expires = c["expires"]
        if expires:
            exp_time = datetime.strptime(expires, "%a, %d-%b-%Y %H:%M:%S %Z")
            if exp_time < datetime.now(timezone.utc):
                return await self._login()

    async def _make_request(self, method: str, url: str, **kwargs) -> Dict[str, Any]:
        """Универсальный метод для выполнения HTTP запросов"""
        try:
            async with self.client.request(method, url, **kwargs) as response:
                response.raise_for_status()
                return {
                    "success": True,
                    "data": await response.json(),
                    "status": response.status
                }
        except aiohttp.ClientError as e:
            raise HTTPException(status_code=500, detail=f"Network error: {str(e)}") from e
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}") from e

    async def _process_api_response(self, result: Dict, connection_id: str,
                                    get_config: bool = False, email: str = None) -> Dict[str, Any]:
        """Обрабатывает ответ API и возвращает стандартизированный результат"""
        api_data = result["data"]
        if not api_data.get('success', False):
            return {
                "success": False,
                "error": api_data.get('msg', 'Unknown API error'),
                "connection_id": connection_id,
                "data": api_data
            }

        response_data = {
            "success": True,
            "connection_id": connection_id,
            "data": api_data
        }

        if get_config and email:
            response_data["data"] = await self.get_clients_conf(connection_id)

        return response_data

    @auth_required
    async def get_inbounds(self) -> Dict[str, Any]:
        """Получает список inbounds"""
        result = await self._make_request("GET", "panel/api/inbounds/list")

        if result["success"]:
            for obj in result["data"].get('obj', []):
                obj['settings'] = json.loads(obj['settings'])
                obj['streamSettings'] = json.loads(obj['streamSettings'])
                obj['sniffing'] = json.loads(obj['sniffing'])

        return result

    async def find_first_inbound_id(self) -> int:
        inbounds = await self.get_inbounds()
        if not inbounds:
            raise HTTPException(status_code=404, detail="No inbounds found")
        return inbounds['data']['obj'][0]['id']

    @auth_required
    async def get_inbound(self, inbound_id: int) -> Dict[str, Any]:
        """Получает список inbounds"""
        result = await self._make_request("GET", f"panel/api/inbounds/get/{inbound_id}")

        if result["success"]:
            obj = result["data"].get('obj', {})
            obj['settings'] = json.loads(obj['settings'])
            obj['streamSettings'] = json.loads(obj['streamSettings'])
            obj['sniffing'] = json.loads(obj['sniffing'])

        return result

    async def get_clients_conf(self, identifier: str | None = None) -> list:
        """Получает конфигурации клиентов"""
        inbounds = (await self.get_inbounds()).get('data', {}).get('obj', [])
        links = []

        for inbound in inbounds:
            caption = "Германия🇩🇪"
            if identifier:
                links.extend(generate_vless_link_from_config(inbound, client_uuid=identifier, caption=caption))
            else:
                links.extend(generate_vless_link_from_config(inbound, caption=caption))

        return links

    async def get_clients_stats(self) -> list[ClientStats]:
        """Получает статистику клиентов"""
        inbounds = (await self.get_inbounds()).get('data', {})
        return [ClientStats(**inbound) for inbound in inbounds.get('obj', [{}])[0].get('clientStats', [])]

    async def get_client_stats(self, identifier: uuid.UUID) -> ClientStats:
        """Получает статистику клиентов"""
        inbounds = (await self.get_inbounds()).get('data', {})
        return [ClientStats(**inbound) for inbound in inbounds.get('obj', [{}])[0].get('clientStats', []) if inbound["uuid"] == str(identifier)][0]

    async def get_connections(self, inbound_id: int = 0) -> list[ClientRead]:
        if inbound_id != 0:
            inbound = (await self.get_inbound(inbound_id)).get('data',{}).get('obj', {})
        else:
            inbound_id = await self.find_first_inbound_id()
            inbound = (await self.get_inbound(inbound_id)).get('data',{}).get('obj', {})
        clients = inbound.get('settings', {}).get('clients', [])
        caption = "Германия🇩🇪"
        for client in clients:
            client.update({"inbound_id": inbound_id})
            links = [item['link'] for item in generate_vless_link_from_config(inbound, client_uuid=str(client.get('id')), caption=caption)]
            client.update({
                "link": links[0] if len(links) > 0 else "",
            })
        return [ClientRead(**client) for client in clients]

    async def get_connection(self, obj_id: uuid.UUID, inbound_id: int = 0) -> ClientRead:
        if inbound_id == 0:
            inbound_id = await self.find_first_inbound_id()
        clients = await self.get_connections(inbound_id)
        obj_id_str = str(obj_id)

        client = next((client for client in clients if str(client.id) == obj_id_str), None)
        if client is None:
            raise HTTPException(status_code=404, detail="Client not found")

        return client

    @auth_required
    async def create_connection(self, obj_in: ClientCreate) -> Dict[str, Any]:
        """Создает новое подключение"""
        client_data = obj_in.to_client_data()
        connection_id = client_data['id']
        if not obj_in.inbound_id:
            obj_in.inbound_id = await self.find_first_inbound_id()

        # Формируем данные для multipart/form-data
        form_data = aiohttp.FormData()
        form_data.add_field('id', str(obj_in.inbound_id), content_type='text/plain')
        settings_payload = {"clients": [client_data]}
        form_data.add_field('settings', json.dumps(settings_payload), content_type='text/plain')

        # Выполняем запрос
        result = await self._make_request("POST", "panel/api/inbounds/addClient", data=form_data)

        # Обрабатываем ответ
        return await self._process_api_response(
            result, connection_id, get_config=True, email=obj_in.email
        )

    @auth_required
    async def modify_connection(self, body: ClientUpdate, inbound_id: int = 0) -> Dict[str, Any]:
        """Изменяет существующее подключение"""
        if inbound_id == 0:
            inbound_id = await self.find_first_inbound_id()
        client_data = body.to_client_data()
        print(client_data)

        payload = {
            "id": inbound_id,
            "settings": json.dumps({"clients": [client_data]})
        }

        # Выполняем запрос
        result = await self._make_request("POST", f"panel/api/inbounds/updateClient/{body.id}", json=payload)

        # Обрабатываем ответ
        return await self._process_api_response(
            result, str(body.id), get_config=True, email=body.email
        )

    @auth_required
    async def delete_connection(self, obj_id: uuid.UUID, inbound_id: str = "") -> Dict[str, Any]:
        """Удаляет подключение"""
        if inbound_id == "":
            inbound_id = str(await self.find_first_inbound_id())
        connection_id = str(obj_id)
        url = f"panel/api/inbounds/{inbound_id}/delClient/{connection_id}"

        # Выполняем запрос
        result = await self._make_request("POST", url)

        # Обрабатываем ответ
        processed_result = await self._process_api_response(result, connection_id)

        # Для успешного удаления возвращаем специальный ответ
        if processed_result["success"]:
            processed_result["data"] = "Removed"

        return processed_result

    async def close(self):
        """Закрывает клиентскую сессию"""
        await self.client.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()