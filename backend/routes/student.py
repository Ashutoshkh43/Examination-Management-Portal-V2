
from datetime import datetime, date, time

from flask import Blueprint,request
from flask_security import auth_required, current_user, roles_required
from sqlalchemy import and_, or_

from controllers.database import db
from models.models import Student, Examination, ExaminationSlot, Booking, BookingHistory, Course, Evaluation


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
        'history': [{
            'status': event.status,
            'date': event.event_date.isoformat(),
            'details': event.details,
            'slot_date': event.slot.date.isoformat() if event.slot else None,
            'start_time': event.slot.start_time.strftime('%H:%M') if event.slot else None,
            'end_time': event.slot.end_time.strftime('%H:%M') if event.slot else None
        } for event in booking.history],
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

    current_term_courses = {
        code.strip()
        for code in (student.courses or '').split(',')
        if code.strip()
    }
    available_examinations = Examination.query.join(Course).filter(
        Examination.status == 'Booking Open',
        Course.course_code.in_(current_term_courses)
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
            'published_results': published_results,
            'semester': student.semester,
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
    booking.cancellation_reason = 'Cancelled by student.'
    db.session.add(BookingHistory(
        booking=booking,
        slot_id=booking.slot_id,
        status='Cancelled',
        details=booking.cancellation_reason
    ))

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
    requested_semester = str(data.get('semester') or '').strip()
    if 'semester' in data and requested_semester != (student.semester or ''):
        return {'message': 'Ask the administrator to update your semester.'}, 400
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

    if len(selected_courses) > 4:
        return {'message': 'You can register up to four courses per semester.'}, 400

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


@student_bp.get('/examinations')
@auth_required('token')
@roles_required('student')
def get_student_examinations():
    student = get_student()
    if not student:
        return {'message': 'Student profile not found.'}, 404

    search = str(request.args.get('search') or '').strip().lower()
    course_id = request.args.get('course_id', type=int)
    exam_type = str(request.args.get('examination_type') or '').strip()
    status_filter = str(request.args.get('status') or '').strip()

    current_term_courses = {
        code.strip()
        for code in (student.courses or '').split(',')
        if code.strip()
    }

    query = Examination.query.join(Course).filter(
        Examination.status != 'Draft',
        Course.course_code.in_(current_term_courses)
    )
    if course_id:
        query = query.filter(Examination.course_id == course_id)
    if exam_type:
        query = query.filter(Examination.examination_type == exam_type)
    if status_filter:
        query = query.filter(Examination.status == status_filter)

    examinations = query.order_by(
        Examination.slot_booking_start.desc(),
        Examination.id.desc()
    ).all()

    active_bookings = Booking.query.filter(
        Booking.student_id == student.id,
        Booking.status != 'Cancelled'
    ).all()
    booking_by_exam = {b.examination_id: b for b in active_bookings}

    now = datetime.now()
    rows = []
    for exam in examinations:
        searchable = ' '.join([
            str(exam.id),
            exam.examination_name,
            exam.examination_type,
            exam.course.course_code,
            exam.course.course_name
        ]).lower()
        if search and search not in searchable:
            continue

        available_slots = [
            s for s in exam.slots
            if s.status == 'Available' and s.available_seats > 0
        ]
        my_booking = booking_by_exam.get(exam.id)
        booking_open = (
            exam.status == 'Booking Open'
            and exam.slot_booking_start <= now <= exam.slot_booking_end
        )

        rows.append({
            'id': exam.id,
            'course_id': exam.course_id,
            'course_code': exam.course.course_code,
            'course_name': exam.course.course_name,
            'examination_name': exam.examination_name,
            'examination_type': exam.examination_type,
            'duration': exam.duration,
            'maximum_marks': exam.maximum_marks,
            'slot_creation_start': exam.slot_creation_start.isoformat(),
            'slot_creation_end': exam.slot_creation_end.isoformat(),
            'slot_booking_start': exam.slot_booking_start.isoformat(),
            'slot_booking_end': exam.slot_booking_end.isoformat(),
            'status': exam.status,
            'booking_open': booking_open,
            'available_slot_count': len(available_slots),
            'total_available_seats': sum(s.available_seats for s in available_slots),
            'my_booking': {
                'booking_id': my_booking.id,
                'slot_id': my_booking.slot_id,
                'status': my_booking.status
            } if my_booking else None
        })

    return {
        'examinations': rows,
        'semester': student.semester,
    }, 200


@student_bp.get('/examinations/<int:examination_id>/slots')
@auth_required('token')
@roles_required('student')
def get_examination_slots(examination_id):
    student = get_student()
    if not student:
        return {'message': 'Student profile not found.'}, 404

    exam = db.session.get(Examination, examination_id)
    if not exam or exam.status == 'Draft':
        return {'message': 'Examination not found.'}, 404

    current_term_courses = {
        code.strip()
        for code in (student.courses or '').split(',')
        if code.strip()
    }
    if exam.course.course_code not in current_term_courses:
        return {'message': 'This examination is not part of your current registered courses.'}, 403

    my_booking = Booking.query.filter(
        Booking.student_id == student.id,
        Booking.examination_id == exam.id,
        Booking.status != 'Cancelled'
    ).first()

    now = datetime.now()
    booking_open = (
        exam.status == 'Booking Open'
        and exam.slot_booking_start <= now <= exam.slot_booking_end
    )

    slots = ExaminationSlot.query.filter(
        ExaminationSlot.examination_id == exam.id,
        ExaminationSlot.status != 'Cancelled'
    ).order_by(
        ExaminationSlot.date.asc(),
        ExaminationSlot.start_time.asc()
    ).all()

    slot_rows = []
    for slot in slots:
        display_status = 'Full' if slot.available_seats <= 0 else slot.status
        is_booked_by_me = bool(my_booking and my_booking.slot_id == slot.id)
        can_book = (
            booking_open
            and my_booking is None
            and slot.status == 'Available'
            and slot.available_seats > 0
        )
        slot_rows.append({
            'id': slot.id,
            'examination_id': slot.examination_id,
            'date': slot.date.isoformat(),
            'start_time': slot.start_time.strftime('%H:%M'),
            'end_time': slot.end_time.strftime('%H:%M'),
            'examiner_name': slot.examiner.fullname if slot.examiner else 'Not Assigned',
            'capacity': slot.maximum_student_capacity,
            'available_seats': slot.available_seats,
            'status': display_status,
            'is_booked_by_me': is_booked_by_me,
            'can_book': can_book,
            'meeting_link': slot.meeting_link if is_booked_by_me else None
        })

    return {
        'examination': {
            'id': exam.id,
            'examination_name': exam.examination_name,
            'examination_type': exam.examination_type,
            'course_code': exam.course.course_code,
            'course_name': exam.course.course_name,
            'duration': exam.duration,
            'maximum_marks': exam.maximum_marks,
            'slot_booking_start': exam.slot_booking_start.isoformat(),
            'slot_booking_end': exam.slot_booking_end.isoformat(),
            'status': exam.status,
            'booking_open': booking_open,
            'already_booked': my_booking is not None,
        },
        'slots': slot_rows
    }, 200


@student_bp.post('/bookings')
@auth_required('token')
@roles_required('student')
def create_booking():
    student = get_student()
    if not student:
        return {'message': 'Student profile not found.'}, 404

    data = request.get_json(silent=True) or {}
    try:
        slot_id = int(data.get('slot_id'))
    except (TypeError, ValueError):
        return {'message': 'Select a valid examination slot.'}, 400

    slot = db.session.get(ExaminationSlot, slot_id)
    if not slot or slot.status in ('Cancelled', 'Completed'):
        return {'message': 'Selected examination slot is not available.'}, 404

    exam = slot.examination
    current_term_courses = {
        code.strip()
        for code in (student.courses or '').split(',')
        if code.strip()
    }
    if exam.course.course_code not in current_term_courses:
        return {'message': 'You can only book examinations for your current registered courses.'}, 403

    if not student.semester:
        return {'message': 'Ask the administrator to assign your current semester before booking.'}, 400
    if exam.status != 'Booking Open':
        return {'message': 'Student slot booking is closed for this examination.'}, 400

    now = datetime.now()
    if now < exam.slot_booking_start or now > exam.slot_booking_end:
        return {'message': 'Current time is outside the booking period for this examination.'}, 400

    existing_booking = Booking.query.filter_by(
        student_id=student.id,
        examination_id=exam.id
    ).first()
    if existing_booking and existing_booking.status != 'Cancelled':
        return {'message': 'You have already booked a slot for this examination.'}, 409
    if slot.status == 'Full' or slot.available_seats <= 0:
        return {'message': 'This examination slot is full.'}, 409

    if existing_booking and existing_booking.status == 'Cancelled':
        existing_booking.slot_id = slot.id
        existing_booking.booking_date = datetime.utcnow()
        existing_booking.status = 'Booked'
        existing_booking.cancellation_reason = None
        existing_booking.cancelled_at = None
        booking = existing_booking
    else:
        booking = Booking(
            student_id=student.id,
            slot_id=slot.id,
            examination_id=exam.id,
            status='Booked'
        )
        db.session.add(booking)

    db.session.add(BookingHistory(
        booking=booking,
        slot_id=slot.id,
        status='Booked'
    ))

    slot.available_seats -= 1
    if slot.available_seats <= 0:
        slot.available_seats = 0
        slot.status = 'Full'

    db.session.commit()
    return {
        'message': 'Examination slot booked successfully.',
        'booking': serialize_booking(booking)
    }, 201


@student_bp.get('/bookings')
@auth_required('token')
@roles_required('student')
def get_student_bookings():
    student = get_student()
    if not student:
        return {'message': 'Student profile not found.'}, 404

    bookings = Booking.query.join(
        ExaminationSlot,
        Booking.slot_id == ExaminationSlot.id
    ).filter(
        Booking.student_id == student.id
    ).order_by(
        ExaminationSlot.date.desc(),
        ExaminationSlot.start_time.desc(),
        Booking.booking_date.desc()
    ).all()

    rows = []
    for booking in bookings:
        item = serialize_booking(booking)
        exam = booking.examination
        evaluation = booking.evaluation
        published = bool(
            exam.results_published
            and evaluation
            and evaluation.status in ('Submitted', 'Evaluated')
        )
        item['examination_status'] = exam.status
        item['maximum_marks'] = exam.maximum_marks
        item['evaluation_status'] = evaluation.status if evaluation else 'Pending'
        item['results_published'] = published
        item['total_marks'] = evaluation.total_marks if published else None
        item['remarks'] = evaluation.remarks if published else None
        item['cancellation_reason'] = booking.cancellation_reason
        rows.append(item)

    return {'bookings': rows}, 200


@student_bp.get('/results')
@auth_required('token')
@roles_required('student')
def get_student_results():
    student = get_student()
    if not student:
        return {'message': 'Student profile not found.'}, 404

    bookings = Booking.query.join(
        Examination,
        Booking.examination_id == Examination.id
    ).join(
        Evaluation,
        Evaluation.booking_id == Booking.id
    ).filter(
        Booking.student_id == student.id,
        Booking.status != 'Cancelled',
        Examination.results_published.is_(True),
        Evaluation.status.in_(['Submitted', 'Evaluated'])
    ).order_by(
        Examination.published_at.desc(),
        Evaluation.evaluation_date.desc()
    ).all()

    results = []
    for booking in bookings:
        exam = booking.examination
        evaluation = booking.evaluation
        slot = booking.slot
        max_marks = exam.maximum_marks or 0
        total_marks = evaluation.total_marks or 0
        percentage = round((total_marks / max_marks) * 100, 1) if max_marks else 0

        criteria = [
            {
                'criterion_name': mark.rubric.criterion_name,
                'maximum_marks': mark.rubric.maximum_marks,
                'weightage': mark.rubric.weightage,
                'marks_obtained': mark.marks_obtained
            }
            for mark in evaluation.rubric_marks
        ]

        results.append({
            'booking_id': booking.id,
            'examination_id': exam.id,
            'examination_name': exam.examination_name,
            'examination_type': exam.examination_type,
            'course_code': exam.course.course_code,
            'course_name': exam.course.course_name,
            'slot_date': slot.date.isoformat(),
            'start_time': slot.start_time.strftime('%H:%M'),
            'end_time': slot.end_time.strftime('%H:%M'),
            'examiner_name': evaluation.examiner.fullname if evaluation.examiner else (
                slot.examiner.fullname if slot.examiner else 'Not Assigned'
            ),
            'total_marks': evaluation.total_marks,
            'maximum_marks': exam.maximum_marks,
            'percentage': percentage,
            'remarks': evaluation.remarks,
            'evaluation_date': evaluation.evaluation_date.strftime('%Y-%m-%d %H:%M') if evaluation.evaluation_date else None,
            'published_at': exam.published_at.strftime('%Y-%m-%d %H:%M') if exam.published_at else None,
            'criteria': criteria
        })

    return {'results': results}, 200
