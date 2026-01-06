from flask import Flask, jsonify, request, make_response
from flask.views import MethodView
from models import Advertisement, Session
from errors import HttpError
from sqlalchemy.exc import IntegrityError
from schema import validate, CreateAdvertisementRequest, UpdateAdvertisementRequest
import os

app = Flask("advertisements_app")

@app.errorhandler(HttpError)
def error_handler(err: HttpError):
    http_response = jsonify({"error": err.message})
    http_response.status_code = err.status_code
    return http_response

@app.before_request
def before_request():
    session = Session()
    request.session = session

@app.after_request
def after_request(response):
    request.session.close()
    return response

def get_advertisement_by_id(ad_id: int):
    ad = request.session.get(Advertisement, ad_id)
    if ad is None:
        raise HttpError(404, "advertisement not found")
    return ad

def add_advertisement(ad: Advertisement):
    request.session.add(ad)
    try:
        request.session.commit()
    except IntegrityError:
        raise HttpError(409, "database error")
    except Exception as e:
        raise HttpError(500, str(e))

class AdvertisementViews(MethodView):
    
    # GET - получение всех объявлений
    def get(self, ad_id: int = None):
        if ad_id is None:
            # Получение всех объявлений с пагинацией
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 10, type=int)
            
            # Фильтрация по владельцу
            owner = request.args.get('owner')
            
            query = request.session.query(Advertisement)
            
            if owner:
                query = query.filter(Advertisement.owner == owner)
            
            # Сортировка по дате создания (новые сначала)
            ads = query.order_by(Advertisement.created_at.desc()).all()
            
            # Пагинация
            total = len(ads)
            start = (page - 1) * per_page
            end = start + per_page
            paginated_ads = ads[start:end]
            
            response_data = {
                "advertisements": [ad.json for ad in paginated_ads],
                "total": total,
                "page": page,
                "per_page": per_page,
                "pages": (total + per_page - 1) // per_page
            }
            
            # Если запрос из браузера, возвращаем HTML
            if 'text/html' in request.headers.get('Accept', ''):
                html = "<h1>Все объявления</h1>"
                html += f"<p>Найдено: {total} объявлений</p>"
                for ad in paginated_ads:
                    html += f"""
                    <div style="border:1px solid #ccc; padding:10px; margin:10px;">
                        <h3>{ad.title}</h3>
                        <p>{ad.description}</p>
                        <p><small>Владелец: {ad.owner} | Создано: {ad.created_at}</small></p>
                        <a href="/advertisements/{ad.id}">Подробнее</a>
                    </div>
                    """
                return html
            else:
                return jsonify(response_data)
        else:
            # Получение одного объявления
            ad = get_advertisement_by_id(ad_id)
            
            # Если запрос из браузера
            if 'text/html' in request.headers.get('Accept', ''):
                return f"""
                <h1>{ad.title}</h1>
                <p><strong>Описание:</strong> {ad.description}</p>
                <p><strong>Владелец:</strong> {ad.owner}</p>
                <p><strong>Дата создания:</strong> {ad.created_at}</p>
                <a href="/advertisements">Назад к списку</a>
                """
            else:
                return jsonify(ad.json)
    
    # POST - создание нового объявления
    def post(self):
        json_data = validate(CreateAdvertisementRequest, request.json)
        
        ad = Advertisement(
            title=json_data["title"],
            description=json_data["description"],
            owner=json_data["owner"]
        )
        
        add_advertisement(ad)
        return jsonify(ad.id_json), 201
    
    # PATCH - обновление объявления
    def patch(self, ad_id: int):
        json_data = validate(UpdateAdvertisementRequest, request.json)
        ad = get_advertisement_by_id(ad_id)
        
        if "title" in json_data:
            ad.title = json_data["title"]
        if "description" in json_data:
            ad.description = json_data["description"]
        if "owner" in json_data:
            ad.owner = json_data["owner"]
        
        add_advertisement(ad)
        return jsonify(ad.id_json)
    
    # DELETE - удаление объявления
    def delete(self, ad_id: int):
        ad = get_advertisement_by_id(ad_id)
        request.session.delete(ad)
        try:
            request.session.commit()
        except Exception as e:
            raise HttpError(500, str(e))
        
        return jsonify({"status": "deleted", "id": ad_id})

# Создание view
advertisement_view = AdvertisementViews.as_view("advertisement_view")

# Регистрация маршрутов
app.add_url_rule(
    "/advertisements",
    view_func=advertisement_view,
    methods=["GET", "POST"]
)

app.add_url_rule(
    "/advertisements/<int:ad_id>",
    view_func=advertisement_view,
    methods=["GET", "PATCH", "DELETE"]
)

# Дополнительный маршрут для поиска
@app.route("/advertisements/search", methods=["GET"])
def search_advertisements():
    query = request.args.get('q', '')
    
    if not query:
        raise HttpError(400, "search query is required")
    
    session = Session()
    try:
        # Поиск по заголовку и описанию
        results = session.query(Advertisement).filter(
            Advertisement.title.ilike(f'%{query}%') |
            Advertisement.description.ilike(f'%{query}%')
        ).order_by(Advertisement.created_at.desc()).all()
        
        # HTML для браузера
        if 'text/html' in request.headers.get('Accept', ''):
            html = f"<h1>Результаты поиска: '{query}'</h1>"
            html += f"<p>Найдено: {len(results)} объявлений</p>"
            for ad in results:
                html += f"""
                <div style="border:1px solid #ccc; padding:10px; margin:10px;">
                    <h3>{ad.title}</h3>
                    <p>{ad.description}</p>
                    <p><small>Владелец: {ad.owner} | Создано: {ad.created_at}</small></p>
                    <a href="/advertisements/{ad.id}">Подробнее</a>
                </div>
                """
            return html
        else:
            return jsonify({
                "query": query,
                "results": [ad.json for ad in results],
                "count": len(results)
            })
    finally:
        session.close()

# Корневой роут
@app.route("/")
def index():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Advertisement API</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            h1 { color: #333; }
            .endpoint { background: #f5f5f5; padding: 15px; margin: 10px 0; border-radius: 5px; }
            pre { background: #333; color: #fff; padding: 10px; border-radius: 5px; }
            a { color: #0066cc; text-decoration: none; }
            a:hover { text-decoration: underline; }
        </style>
    </head>
    <body>
        <h1>📢 REST API для объявлений</h1>
        
        <div class="endpoint">
            <h2>📋 GET <a href="/advertisements">/advertisements</a></h2>
            <p>Получить все объявления</p>
        </div>
        
        <div class="endpoint">
            <h2>➕ POST /advertisements</h2>
            <p>Создать новое объявление</p>
            <pre>curl -X POST http://192.168.31.180:5001/advertisements \\
  -H "Content-Type: application/json" \\
  -d '{"title":"Продам машину","description":"Хорошая машина","owner":"Иван"}'</pre>
        </div>
        
        <div class="endpoint">
            <h2>🔍 GET <a href="/advertisements/search?q=test">/advertisements/search?q=запрос</a></h2>
            <p>Поиск объявлений</p>
        </div>
        
        <div class="endpoint">
            <h2>📄 GET /advertisements/{id}</h2>
            <p>Получить объявление по ID</p>
            <p>Пример: <a href="/advertisements/1">/advertisements/1</a></p>
        </div>
        
        <div class="endpoint">
            <h2>✏️ PATCH /advertisements/{id}</h2>
            <p>Обновить объявление</p>
            <pre>curl -X PATCH http://192.168.31.180:5001/advertisements/1 \\
  -H "Content-Type: application/json" \\
  -d '{"description":"Отличное состояние"}'</pre>
        </div>
        
        <div class="endpoint">
            <h2>🗑️ DELETE /advertisements/{id}</h2>
            <p>Удалить объявление</p>
            <pre>curl -X DELETE http://192.168.31.180:5001/advertisements/1</pre>
        </div>
        
        <p><strong>Ваш IP:</strong> 192.168.31.180:5001</p>
        <p><strong>Локальный адрес:</strong> <a href="http://127.0.0.1:5001">127.0.0.1:5001</a></p>
    </body>
    </html>
    """

# Старт сервера
if __name__ == "__main__":
    print("\n" + "="*50)
    print("📢 Advertisement API запущен!")
    print(f"🌐 Локальный адрес: http://127.0.0.1:5001")
    print(f"🌐 Сетевой адрес:   http://192.168.31.180:5001")
    print("="*50 + "\n")
    app.run(host="0.0.0.0", port=5001, debug=True)