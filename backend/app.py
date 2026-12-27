from flask import Flask,request, jsonify, redirect
from flask_security import Security, SQLAlchemyUserDatastore, utils
from flask_cors import CORS

from config import Config
from controllers.database import db
from controllers.cache import cache
from models.models import User, Role, Booking, BookingHistory, ExaminationReminder, BackgroundJob


app = Flask(__name__)
app.config.from_object(Config)

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                "http://localhost:5173",
                "http://127.0.0.1:5173"
            ],
            "allow_headers": [
                "Content-Type",
                "Authentication-Token"
            ],
            "methods": [
                "GET",
                "POST",
                "PUT",
                "DELETE",
                "PATCH"
            ]
        }
    }
)
db.init_app(app)
cache.init_app(app)

user_datastore = SQLAlchemyUserDatastore(db,User,Role)
security = Security(app,user_datastore)


with app.app_context():
    db.create_all()
    if not BookingHistory.query.first():
        for booking in Booking.query.order_by(Booking.booking_date).all():
            db.session.add(BookingHistory(
                booking=booking,
                slot_id=booking.slot_id,
                status=booking.status,
                event_date=booking.booking_date,
                details=booking.cancellation_reason
            ))
    admin_role = user_datastore.find_or_create_role(
        name='admin',
        description='Administrator'
    )
    user_datastore.find_or_create_role(
        name='examiner',
        description='Examiner'
    )
    user_datastore.find_or_create_role(
        name='student',
        description='Student'
    )
    admin = user_datastore.find_user(
        email=app.config['ADMIN_EMAIL']
    )
    if not admin:
        user_datastore.create_user(
            email=app.config['ADMIN_EMAIL'],
            password=utils.hash_password(app.config['ADMIN_PASSWORD']),
            roles=[admin_role]
        )
        print('Admin created successfully')
    db.session.commit()

from routes import register_routes
register_routes(app)

@app.route('/')
def home():
    return {
        'message': 'Examination Management Portal API is running'
    }
if __name__ == '__main__':
    app.run(debug=True)
