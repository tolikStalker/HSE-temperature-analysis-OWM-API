import requests
import httpx
import asyncio


def get_current_temp(city, api_key):
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key.strip(), "units": "metric"}

    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        cod = str(data.get("cod"))
        if cod != "200":
            return {
                "success": False,
                "error": data.get("message", "Unknown error"),
                "code": cod,
                "temp": None,
            }

        temp = data["main"]["temp"]
        return {"success": True, "temp": temp, "error": None}

    except Exception as e:
        return {
            "success": False,
            "error": str(e) or "Unknown Error",
            "code": None,
            "temp": None,
        }


async def get_current_temp_async(city, api_key):
    """
    Выводы по использованию асинхронности (Async vs Sync):
    1. Синхронный подход через requests блокирует выполнение программы до получения ответа.
    Это просто, но неэффективно если нужно сделать много запросов.
    2. Асинхронный подход через httpx и asyncio позволяет не блокировать основной поток
    во время ожидания ответа от сервера.
    3. Для одного запроса выигрыш во времени незаметен. Но если запрашивать погоду для 10 городов
    одновременно, async будет быстрее.
    ВЫВОД: ответ от сервера приходит очень быстро, поэтому асинхронность не приносит выигрыша.
    """
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key.strip(), "units": "metric"}

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params)
            data = response.json()

        cod = str(data.get("cod"))
        if cod != "200":
            return {
                "success": False,
                "error": data.get("message", "Unknown error"),
                "code": cod,
                "temp": None,
            }

        temp = data["main"]["temp"]
        return {"success": True, "temp": temp, "error": None}

    except Exception as e:
        return {
            "success": False,
            "error": str(e) or "Unknown Error",
            "code": None,
            "temp": None,
        }
