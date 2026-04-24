import sys


def main() -> None:
    if len(sys.argv) == 1:
        # No arguments: launch the web interface
        from .app import flask_app
        from . import database as db

        db.init_db()
        print("Metas Tracker")
        print("Acesse: http://127.0.0.1:5000")
        print("Pressione Ctrl+C para encerrar.\n")
        flask_app.run(host="127.0.0.1", port=5000, debug=False)
    else:
        # Arguments passed: use the CLI
        from .cli import app
        app()


main()
