import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template

import db

load_dotenv()


def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "dev-only-change-me")
    db.init_app(app)

    # Each page is a blueprint in routes/ (one per group member)
    from routes.songs import bp as songs_bp          # Member 2 (Ilgın) - MySQL
    from routes.podcasts import bp as podcasts_bp    # Member 3 (Ceylin) - MySQL
    from routes.concerts import bp as concerts_bp    # Member 4 (Mahmut) - MySQL
    from routes.reviews import bp as reviews_bp      # Member 1 (Artun) - MongoDB

    for bp in (songs_bp, podcasts_bp, concerts_bp, reviews_bp):
        app.register_blueprint(bp)

    @app.route("/")
    def dashboard():
        return render_template("dashboard.html", status=db.check_connections())

    @app.route("/health")
    def health():
        return jsonify(db.check_connections())

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "1") == "1", port=int(os.getenv("PORT", "5001")))
