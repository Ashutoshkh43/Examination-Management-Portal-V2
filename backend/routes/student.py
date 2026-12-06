
from datetime import datetime, date, time

from flask import Blueprint,request
from flask_security import auth_required, current_user, roles_required
from sqlalchemy import and_, or_

from controllers.database import db
from models.models import Student, Examination, ExaminationSlot, Booking,Course


student_bp = Blueprint('student', __name__)


def get_student():
    return Student.query.filter_by(user_id=current_user.id).first()


def serialize_booking(booking):
    slot = booking.slot
    examination = booking.examination

    return {
        'booking_id': booking.id,
        'examination_id': examination.id,
        'examination_name': examination.examination_name,
        'examination_type': examination.examination_type,
        'course_code': examination.course.course_code,
        'slot_id': slot.id,
        'slot_date': slot.date.isoformat(),
        'start_time': slot.start_time.strftime('%H:%M'),
        'end_time': slot.end_time.strftime('%H:%M'),
        'examiner_name': slot.examiner.fullname if slot.examiner else 'Not assigned',
        'meeting_link': slot.meeting_link,
        'status': booking.status,
        'booking_date': booking.booking_date.strftime('%Y-%m-%d %H:%M'),
        'booking_deadline': examination.slot_booking_end.isoformat(),
        'can_cancel': (
            booking.status == 'Booked'
            and datetime.now() <= examination.slot_booking_end
        )
    }


@student_bp.get('/dashboard')
@auth_required('token')
@roles_required('student')
def student_dashboard():
    student = get_student()

    if not student:
        return {'message': 'Student profile not found.'}, 404

    now = datetime.now()
    today = date.today()

    total_examinations = Examination.query.count()

    available_examinations = Examination.query.filter_by(
        status='Booking Open'
    ).count()

    my_bookings = Booking.query.filter_by(
        student_id=student.id
    ).filter(
        Booking.status != 'Cancelled'
    ).count()

    upcoming_query = Booking.query.join(
        ExaminationSlot,
        Booking.slot_id == ExaminationSlot.id
    ).filter(
        Booking.student_id == student.id,
        Booking.status == 'Booked',
        or_(
            ExaminationSlot.date > today,
            and_(
                ExaminationSlot.date == today,
                ExaminationSlot.start_time >= now.time()
            )
        )
    )

    upcoming_examinations = upcoming_query.count()

    upcoming_bookings = upcoming_query.order_by(
        ExaminationSlot.date.asc(),
        ExaminationSlot.start_time.asc()
    ).limit(5).all()

    recent_bookings = Booking.query.filter_by(
        student_id=student.id
    ).order_by(
        Booking.booking_date.desc()
    ).limit(5).all()

    published_results = db.session.query(
        Examination.id
    ).join(
        Booking,
        Booking.examination_id == Examination.id
    ).filter(
        Booking.student_id == student.id,
        Booking.status != 'Cancelled',
        Examination.results_published.is_(True)
    ).distinct().count()

    return {
        'role': 'student',
        'dashboard': 'Student Dashboard',
        'message': 'Welcome Student',
        'stats': {
            'available_examinations': available_examinations,
            'my_bookings': my_bookings,
            'upcoming_examinations': upcoming_examinations,
            'published_results': published_results
        },
        'upcoming_bookings': [
            serialize_booking(booking)
            for booking in upcoming_bookings
        ],
        'recent_bookings': [
            serialize_booking(booking)
            for booking in recent_bookings
        ]
    }, 200


@student_bp.delete('/bookings/<int:booking_id>')
@auth_required('token')
@roles_required('student')
def cancel_booking(booking_id):
    student = get_student()

    if not student:
        return {'message': 'Student profile not found.'}, 404

    booking = Booking.query.filter_by(
        id=booking_id,
        student_id=student.id
    ).first()

    if not booking:
        return {'message': 'Booking not found.'}, 404

    if booking.status != 'Booked':
        return {'message': 'Only active bookings can be cancelled.'}, 400

    if datetime.now() > booking.examination.slot_booking_end:
        return {'message': 'The booking cancellation deadline has passed.'}, 400

    booking.status = 'Cancelled'
    booking.cancelled_at = datetime.now()

    slot = booking.slot
    if slot.status == 'Full':
        slot.status = 'Available'

    if slot.available_seats < slot.maximum_student_capacity:
        slot.available_seats += 1

    db.session.commit()

    return {
        'message': 'Booking cancelled successfully.'
    }, 200


@student_bp.get('/courses')
@auth_required('token')
@roles_required('student')
def get_student_courses():
    courses = Course.query.filter_by(status='active').order_by(
        Course.course_code
    ).all()

    return {
        'courses': [
            {
                'id': course.id,
                'course_code': course.course_code,
                'course_name': course.course_name
            }
            for course in courses
        ]
    }, 200


@student_bp.get('/profile')
@auth_required('token')
@roles_required('student')
def get_student_profile():
    student = Student.query.filter_by(
        user_id=current_user.id
    ).first()

    if not student:
        return {'message': 'Student profile not found.'}, 404

    selected_courses = [
        code.strip()
        for code in (student.courses or '').split(',')
        if code.strip()
    ]

    return {
        'profile': {
            'id': student.id,
            'fullname': student.fullname,
            'email': current_user.email,
            'registration_number': student.registration_number,
            'department': student.department,
            'semester': student.semester,
            'contact': student.contact,
            'courses': selected_courses
        }
    }, 200


@student_bp.put('/profile')
@auth_required('token')
@roles_required('student')
def update_student_profile():
    student = Student.query.filter_by(
        user_id=current_user.id
    ).first()

    if not student:
        return {'message': 'Student profile not found.'}, 404

    data = request.get_json() or {}

    fullname = str(data.get('fullname') or '').strip()
    department = str(data.get('department') or '').strip()
    semester = str(data.get('semester') or '').strip()
    contact = str(data.get('contact') or '').strip()
    selected_courses = data.get('courses', [])

    if not fullname:
        return {'message': 'Full name is required.'}, 400

    if not isinstance(selected_courses, list):
        return {'message': 'Courses must be provided as a list.'}, 400

    selected_courses = list(dict.fromkeys(
        str(code).strip()
        for code in selected_courses
        if str(code).strip()
    ))

    if selected_courses:
        available_codes = {
            course.course_code
            for course in Course.query.filter(
                Course.status == 'active',
                Course.course_code.in_(selected_courses)
            ).all()
        }

        invalid_codes = [
            code for code in selected_courses
            if code not in available_codes
        ]

        if invalid_codes:
            return {
                'message': 'One or more selected courses are invalid or inactive.',
                'invalid_courses': invalid_codes
            }, 400

    student.fullname = fullname
    student.department = department
    student.semester = semester
    student.contact = contact
    student.courses = ','.join(selected_courses)
    student.updated_at = datetime.utcnow()

    db.session.commit()

    return {
        'message': 'Student profile updated successfully.',
        'profile': {
            'fullname': student.fullname,
            'email': current_user.email,
            'registration_number': student.registration_number,
            'department': student.department,
            'semester': student.semester,
            'contact': student.contact,
            'courses': selected_courses
        }
    }, 200
