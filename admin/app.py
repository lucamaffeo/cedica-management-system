from dotenv import load_dotenv

# Cargar admin/.env antes de importar la configuración
load_dotenv()

from src.web import create_app  # noqa: E402

app = create_app()


if __name__ == "__main__":
    app.run()
