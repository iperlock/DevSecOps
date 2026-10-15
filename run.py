from app import create_app
from app.config import Config

app = create_app(Config)

if __name__ == '__main__':
    print(f"[*] Starting {Config.APP_NAME} on http://{Config.HOST}:{Config.PORT}")
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
