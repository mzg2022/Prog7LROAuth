from requests_oauthlib import OAuth2Session
import os
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'  # РАЗРЕШАЕМ HTTP для localhost
from dotenv import load_dotenv
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse as urlparse
from urllib.parse import parse_qs
import threading

# Загружаем переменные из .env файла
load_dotenv()

# 1. Настройки приложения
CLIENT_ID = os.environ.get("CLIENT_ID")
CLIENT_SECRET = os.environ.get("CLIENT_SECRET")
REDIRECT_URI = "http://localhost:8000/callback"
AUTHORIZATION_BASE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"

# Какие разрешения запрашиваем у пользователя
SCOPE = ["read:user"]  # Доступ к информации о пользователе

print("=== OAuth 2.0 Authorization Code Flow Demo ===")
print(f"Client ID: {CLIENT_ID[:10]}...")
print(f"Redirect URI: {REDIRECT_URI}")
print()

# 2. Создаем OAuth сессию
oauth = OAuth2Session(
    client_id=CLIENT_ID,
    redirect_uri=REDIRECT_URI,
    scope=SCOPE
)

# 3. Генерируем URL для авторизации
authorization_url, state = oauth.authorization_url(
    AUTHORIZATION_BASE_URL,
    state="my_random_state_string"  # Защита от CSRF атак
)

print(f"State parameter: {state}")
print(f"\nПерейдите по ссылке для авторизации:")
print(authorization_url)
print("\nИли я открою браузер автоматически...")

# Автоматически открываем браузер
webbrowser.open(authorization_url)

# 4. Создаем простой HTTP сервер для обработки callback
class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Парсим URL
        parsed_url = urlparse.urlparse(self.path)
        
        if parsed_url.path == '/callback':
            query_params = parse_qs(parsed_url.query)
            
            # Проверяем state (защита от CSRF)
            if 'state' in query_params and query_params['state'][0] == state:
                if 'code' in query_params:
                    auth_code = query_params['code'][0]
                    print(f"\nПолучен authorization code: {auth_code[:20]}...")
                    
                    # Отправляем ответ пользователю
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    self.wfile.write(b"""
                    <html><body>
                    <h2>Authorization Successful!</h2>
                    <p>You can close this window and return to the terminal.</p>
                    </body></html>
                    """)
                    
                    # Сохраняем код для дальнейшего использования
                    self.server.auth_code = auth_code
                    self.server.callback_received = True
                    
                elif 'error' in query_params:
                    error = query_params['error'][0]
                    print(f"\nОшибка авторизации: {error}")
            else:
                print("\nОшибка: State parameter mismatch!")
        
        else:
            self.send_response(404)
            self.end_headers()

# 5. Запускаем сервер для получения callback
def run_server():
    server = HTTPServer(('localhost', 8000), CallbackHandler)
    server.auth_code = None
    server.callback_received = False
    print("\nСервер запущен на http://localhost:8000")
    print("Ожидаем callback от GitHub...")
    
    # Запускаем сервер в отдельном потоке
    server_thread = threading.Thread(target=server.serve_forever)
    server_thread.daemon = True
    server_thread.start()
    
    # Ждем получения callback
    while not server.callback_received:
        pass
    
    # Останавливаем сервер
    server.shutdown()
    return server.auth_code

# 6. Получаем authorization code через callback
auth_code = run_server()

if auth_code:
    print("\n" + "="*50)
    print("ШАГ 4: Обмен authorization code на access token")
    print("="*50)
    
    try:
        # 7. Обмениваем код на токен
        token = oauth.fetch_token(
            TOKEN_URL,
            authorization_response=f"{REDIRECT_URI}?code={auth_code}&state={state}",
            client_secret=CLIENT_SECRET,
            include_client_id=True
        )
        
        print("\n Токен успешно получен!")
        print(f"Access Token: {token['access_token'][:30]}...")
        print(f"Token Type: {token.get('token_type', 'N/A')}")
        print(f"Scope: {token.get('scope', 'N/A')}")
        
        # 8. Используем токен для доступа к API
        print("\n" + "="*50)
        print("ШАГ 5: Запрос к защищенному ресурсу (GitHub API)")
        print("="*50)
        
        # Делаем запрос к GitHub API
        response = oauth.get("https://api.github.com/user")
        
        if response.status_code == 200:
            user_data = response.json()
            print("\n Данные пользователя получены!")
            print(f"Имя: {user_data.get('name', 'Не указано')}")
            print(f"Логин: {user_data.get('login')}")
            print(f"ID: {user_data.get('id')}")
            print(f"URL профиля: {user_data.get('html_url')}")
            print(f"Аватар: {user_data.get('avatar_url')}")
        else:
            print(f"\n Ошибка при запросе: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"\n Ошибка при получении токена: {e}")
else:
    print("\n Authorization code не получен")

print("\n" + "="*50)
print("Демонстрация OAuth 2.0 Authorization Code Flow завершена!")
print("="*50)