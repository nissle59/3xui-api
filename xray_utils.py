import urllib.parse
from typing import Dict, Any, List, Optional

DEFAULT_HOST = "x.omnitunnel.online"


def generate_vless_link_from_config(inbound_config: dict, client_email: Optional[str] = None,
                                    client_uuid: Optional[str] = None, caption: str | None = None) -> List[
    Dict[str, str]]:
    """
    Генерирует VLESS ссылки из конфигурации inbound

    Args:
        inbound_config (dict): Конфигурация inbound
        client_email (str, optional): Email конкретного клиента. Если None - генерирует для всех
        client_uuid (str, optional): UUID конкретного клиента. Если None - генерирует для всех

    Returns:
        list: Список словарей с email и VLESS ссылкой
    """
    results = []
    # print(inbound_config)
    # Получаем настройки stream
    stream_settings = inbound_config.get('streamSettings', {})
    network = stream_settings.get('network', 'tcp')
    security = stream_settings.get('security', '')

    # Базовые параметры
    listen = inbound_config.get('listen', '')
    port = inbound_config.get('port', 443)
    host = listen if listen else DEFAULT_HOST

    # Если host не указан, используем дефолтный
    if not host:
        host = "yandex.ru"  # Заменить на реальный хост

    # Получаем список клиентов
    clients = inbound_config.get('settings', {}).get('clients', [])
    for client in clients:
        client_email_val = client.get('email', '')
        client_uuid_val = client.get('id', '')
        # Фильтрация по email или UUID если указаны
        if (client_email is not None) and (client_email_val != client_email):
            continue
        if (client_uuid is not None) and (client_uuid_val != client_uuid):
            continue

        # Базовые параметры
        params = {
            'type': network,
            'encryption': 'none',
            'security': security
        }

        # Добавляем flow если указан
        flow = client.get('flow', '')
        if flow:
            params['flow'] = flow

        # Обработка разных типов network
        if network == 'ws':
            _handle_ws_params(params, stream_settings)
        elif network == 'grpc':
            _handle_grpc_params(params, stream_settings)
        elif network == 'tcp':
            _handle_tcp_params(params, stream_settings)
        elif network == 'kcp':
            _handle_kcp_params(params, stream_settings)
        elif network == 'quic':
            _handle_quic_params(params, stream_settings)
        elif network == 'http':
            _handle_http_params(params, stream_settings)
        elif network == 'h2':
            _handle_h2_params(params, stream_settings)

        # Обработка security
        if security == 'tls':
            _handle_tls_params(params, stream_settings)
        elif security == 'reality':
            _handle_reality_params(params, stream_settings)
        elif security == 'xtls':
            _handle_xtls_params(params, stream_settings)

        # Формируем строку параметров
        param_string = '&'.join([f"{k}={v}" for k, v in params.items() if v])

        # Создаем ссылку
        vless_link = f"vless://{client_uuid_val}@{host}:{port}?{param_string}#"
        if caption:
            vless_link += caption
        else:
            vless_link += f"{urllib.parse.quote(client_email_val)}"
        results.append({
            'email': client_email_val,
            'uuid': client_uuid_val,
            'link': vless_link
        })

    return results


def _handle_ws_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка WebSocket параметров"""
    ws_settings = stream_settings.get('wsSettings', {})
    path = ws_settings.get('path', '')
    if path:
        params['path'] = urllib.parse.quote(path, safe='')

    host = ws_settings.get('host', '')
    if host:
        params['host'] = host

    headers = ws_settings.get('headers', {})
    if headers:
        # Обработка кастомных заголовков
        pass


def _handle_grpc_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка gRPC параметров"""
    grpc_settings = stream_settings.get('grpcSettings', {})
    service_name = grpc_settings.get('serviceName', '')
    if service_name:
        params['serviceName'] = urllib.parse.quote(service_name, safe='')

    mode = grpc_settings.get('mode', 'gun')
    if mode:
        params['mode'] = mode


def _handle_tcp_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка TCP параметров"""
    tcp_settings = stream_settings.get('tcpSettings', {})
    header = tcp_settings.get('header', {})
    if header.get('type') == 'http':
        params['headerType'] = 'http'
        # Дополнительная обработка HTTP заголовков


def _handle_kcp_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка mKCP параметров"""
    kcp_settings = stream_settings.get('kcpSettings', {})
    seed = kcp_settings.get('seed', '')
    if seed:
        params['seed'] = urllib.parse.quote(seed, safe='')

    header = kcp_settings.get('header', {})
    if header.get('type'):
        params['headerType'] = header['type']


def _handle_quic_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка QUIC параметров"""
    quic_settings = stream_settings.get('quicSettings', {})
    security = quic_settings.get('security', 'none')
    if security != 'none':
        params['quicSecurity'] = security

    key = quic_settings.get('key', '')
    if key:
        params['key'] = urllib.parse.quote(key, safe='')

    header = quic_settings.get('header', {})
    if header.get('type'):
        params['headerType'] = header['type']


def _handle_http_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка HTTP параметров"""
    http_settings = stream_settings.get('httpSettings', {})
    path = http_settings.get('path', '')
    if path:
        params['path'] = urllib.parse.quote(path, safe='')

    host = http_settings.get('host', [])
    if host:
        params['host'] = host[0] if isinstance(host, list) and host else host


def _handle_h2_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка HTTP/2 параметров"""
    h2_settings = stream_settings.get('httpSettings', {})
    path = h2_settings.get('path', '')
    if path:
        params['path'] = urllib.parse.quote(path, safe='')

    host = h2_settings.get('host', [])
    if host:
        params['host'] = ','.join(host) if isinstance(host, list) else host


def _handle_tls_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка TLS параметров"""
    tls_settings = stream_settings.get('tlsSettings', {})

    server_name = tls_settings.get('serverName', '')
    if server_name:
        params['sni'] = server_name

    alpn = tls_settings.get('alpn', [])
    if alpn:
        params['alpn'] = urllib.parse.quote(','.join(alpn), safe='')

    fingerprint = tls_settings.get('settings', {}).get('fingerprint', '')
    if fingerprint:
        params['fp'] = fingerprint

    allow_insecure = tls_settings.get('settings', {}).get('allowInsecure', False)
    if allow_insecure:
        params['allowInsecure'] = '1'


def _handle_reality_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка Reality параметров"""
    reality_settings = stream_settings.get('realitySettings', {})

    public_key = reality_settings.get('publicKey', '')
    if public_key:
        params['pbk'] = public_key

    server_name = reality_settings.get('serverNames', [''])[0] if reality_settings.get('serverNames') else ''
    if server_name:
        params['sni'] = server_name

    short_id = reality_settings.get('shortIds', [''])[0] if reality_settings.get('shortIds') else ''
    if short_id:
        params['sid'] = short_id

    spider_x = reality_settings.get('spiderX', '')
    if spider_x:
        params['spx'] = urllib.parse.quote(spider_x, safe='')

    fingerprint = reality_settings.get('fingerprint', '')
    if fingerprint:
        params['fp'] = fingerprint


def _handle_xtls_params(params: Dict[str, str], stream_settings: Dict[str, Any]) -> None:
    """Обработка XTLS параметров"""
    xtls_settings = stream_settings.get('xtlsSettings', {})

    server_name = xtls_settings.get('serverName', '')
    if server_name:
        params['sni'] = server_name

    alpn = xtls_settings.get('alpn', [])
    if alpn:
        params['alpn'] = urllib.parse.quote(','.join(alpn), safe='')

    fingerprint = xtls_settings.get('settings', {}).get('fingerprint', '')
    if fingerprint:
        params['fp'] = fingerprint
