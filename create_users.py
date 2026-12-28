
from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():

    users = [
        {
            "username": "information",
            "email": "information@test.com",
            "password": "Info123!",
            "role": "professionnel_information"
        },
        {
            "username": "specialiste",
            "email": "specialiste@test.com",
            "password": "Spec123!",
            "role": "specialiste_domaine"
        },
        {
            "username": "decideur",
            "email": "decideur@test.com",
            "password": "Dec123!",
            "role": "decideur_strategique"
        }
    ]

    for data in users:

        existing = User.query.filter_by(
            username=data["username"]
        ).first()

        if not existing:
            user = User(
                username=data["username"],
                email=data["email"],
                role=data["role"]
            )

            user.set_password(data["password"])

            db.session.add(user)

    db.session.commit()

    print("Comptes de test créés avec succès !")
