import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # use_reloader=False : sinon le planificateur serait lancé deux fois
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("DEBUG") == "1",
        use_reloader=False,
        threaded=True,
    )
