from dotenv import load_dotenv

load_dotenv()  # local development: read secrets from the git-ignored .env file

from app import create_app  # noqa: E402  (must import after load_dotenv)
from app.config import Config  # noqa: E402

app = create_app(Config)

if __name__ == "__main__":
    print(f"[*] Starting {Config.APP_NAME} on http://{Config.HOST}:{Config.PORT}")
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
