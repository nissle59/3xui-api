from uuid import UUID

from fastapi import FastAPI, Response
from base64 import b64encode

from api_xray import Portal
from schemas import ClientUpdate, ClientCreate, ClientRead, ClientStats

app = FastAPI()

portal = Portal(
    domain="http://localhost",
    username="admin",
    password="admin"
)

announce = {
    1: "Добро пожаловать в Omni X!\nНаш сервис предоставляет возможность обходить нелепые блокировки на мобильном интернете якобы связанные с беспилотной опасностью =)",
    2: "Всё отлично!"
}


def b64_str(input_str: str, clean: bool = False) -> str:
    if clean:
        return b64encode(input_str.encode('utf-8')).decode('utf-8')
    return "base64: " + b64encode(input_str.encode('utf-8')).decode('utf-8')


@app.get("/users/", response_model=list[ClientRead], response_model_exclude_none=True)
async def get_users(inbound_id: int = 0):
    result = await portal.get_connections(inbound_id)
    return result

@app.get("/inbounds/")
async def get_inbounds():
    result = await portal.get_inbounds()
    return result


@app.get("/users/{record_id}", response_model=ClientRead, response_model_exclude_none=True)
async def get_user(record_id: UUID, inbound_id: int = 0):
    result = await portal.get_connection(record_id, inbound_id)
    return result


@app.post("/users/")
async def create_user(obj_in: ClientCreate):
    result = await portal.create_connection(obj_in)
    return result


@app.patch("/users/{record_id}")
async def update_user(record_id: UUID, obj_in: ClientUpdate):
    result = await portal.modify_connection(obj_in)
    return result


@app.delete("/users/{record_id}")
async def update_user(record_id: UUID):
    result = await portal.delete_connection(record_id)
    return result


@app.get("/stats/", response_model=list[ClientStats])
async def stats():
    clients_stats: list = await portal.get_clients_stats()
    return clients_stats


@app.get("/stats/{user_id}", response_model=ClientStats)
async def stat(user_id: str):
    client_stats: ClientStats = await portal.get_client_stats(user_id)
    return client_stats


async def get_profile_title():
    return "Omni VPN - Подписка X"


async def get_announce():
    return "Добро пожаловать в OmniVPN X!\nНаш сервис предоставляет возможность обходить нелепые блокировки на мобильном интернете якобы связанные с беспилотной опасностью =)"


async def get_support_url():
    return "https://t.me//Omnitunnel"


async def get_website_url():
    return "https://omni-vpn.ru"


async def get_profile_update_interval():
    return 1


@app.get("/sub/{user_id}")
async def subscription(user_id: UUID):
    client_stats: ClientStats = await portal.get_client_stats(user_id)
    client: ClientRead = await portal.get_connection(user_id)
    announce = await get_announce()
    profile_title = await get_profile_title()
    expiryTime = round(client_stats.expiryTime.timestamp()) if client_stats.expiryTime else 0
    headers = {
        "Content-Type": "text/plain",
        "profile-web-page-url": await get_website_url(),
        "support-url": await get_support_url(),
        "profile-title": b64_str(profile_title),
        "profile-update-interval": str(await get_profile_update_interval()),
        "subscription-userinfo": f"upload={client_stats.up}; download={client_stats.down}; total={client_stats.total}; expire={expiryTime};",
        "announce": b64_str(announce)
    }

    r = Response(headers=headers, content=b64_str(client.link, clean=True))
    return r
