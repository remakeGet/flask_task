import requests

BASE = "http://127.0.0.1:5001"

# Тест 1: Создание объявления
print("1. Создание объявления:")
resp = requests.post(f"{BASE}/advertisements", json={
    "title": "Продам квартиру",
    "description": "Студия в центре, свежий ремонт",
    "owner": "Алексей Петров"
})
print(f"Status: {resp.status_code}")
print(f"Response: {resp.json()}")

# Тест 2: Получение всех объявлений
print("\n2. Все объявления:")
resp = requests.get(f"{BASE}/advertisements")
print(f"Status: {resp.status_code}")
print(f"Response: {resp.json()}")

# Тест 3: Получение одного объявления
print("\n3. Одно объявление:")
ad_id = resp.json()["advertisements"][0]["id"]
resp = requests.get(f"{BASE}/advertisements/{ad_id}")
print(f"Status: {resp.status_code}")
print(f"Response: {resp.json()}")

# Тест 4: Обновление объявления
print("\n4. Обновление объявления:")
resp = requests.patch(f"{BASE}/advertisements/{ad_id}", json={
    "description": "Студия в центре, свежий ремонт, мебель включена"
})
print(f"Status: {resp.status_code}")
print(f"Response: {resp.json()}")

# Тест 5: Поиск
print("\n5. Поиск объявлений:")
resp = requests.get(f"{BASE}/advertisements/search?q=квартира")
print(f"Status: {resp.status_code}")
print(f"Response: {resp.json()}")

# Тест 6: Удаление
print("\n6. Удаление объявления:")
resp = requests.delete(f"{BASE}/advertisements/{ad_id}")
print(f"Status: {resp.status_code}")
print(f"Response: {resp.json()}")