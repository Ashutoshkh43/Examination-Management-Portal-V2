from datetime import date, datetime, time

from flask import Blueprint, request
from flask_security import auth_required, current_user, roles_required

from controllers.database import db
from models.models import (
    Booking,
    BookingHistory,
    Evaluation,
    Examination,
    ExaminationRubric,
    Examiner,
    ExaminerAssignment,
    ExaminationSlot,
    RubricMark
)

examiner_bp = Blueprint('examiner', __name__)


def get_current_examiner():
    return Examiner.query.filter_by(user_id=current_user.id).first()


def get_booked_count(slot_id):
    return Booking.query.filter(
        Booking.slot_id == slot_id,
        Booking.status != 'Cancelled'
    ).count()


def get_pending_evaluation_count(examination_id=None, examiner_id=None):
    query = db.session.query(Booking).join(
        ExaminationSlot, Booking.slot_id == ExaminationSlot.id
    ).outerjoin(
        Evaluation, Evaluation.booking_id == Booking.id
    ).filter(
        Booking.status != 'Cancelled',
        Evaluation.id.is_(None)
    )

    if examination_id is not None:
        query = query.filter(ExaminationSlot.examination_id == examination_id)
    if examiner_id is not None:
        query = query.filter(ExaminationSlot.examiner_id == examiner_id)

    return query.count()


@examiner_bp.get('/dashboard')
@auth_required('token')
@roles_required('examiner')
def examiner_dashboard():
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    assignments = ExaminerAssignment.query.filter_by(
        examiner_id=examiner.id, status='active'
    ).all()
    slots = ExaminationSlot.query.filter_by(examiner_id=examiner.id).all()

    total_booked_students = sum(get_booked_count(slot.id) for slot in slots)
    pending_evaluations = get_pending_evaluation_count(examiner_id=examiner.id)

    return {
        'role': 'examiner',
        'stats': {
            'assigned_examinations': len(assignments),
            'total_slots': len(slots),
            'booked_students': total_booked_students,
            'pending_evaluations': pending_evaluations
        }
    }, 200


@examiner_bp.get('/examinations')
@auth_required('token')
@roles_required('examiner')
def get_assigned_examinations():
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    assignments = ExaminerAssignment.query.filter_by(
        examiner_id=examiner.id, status='active'
    ).all()

    examinations = []
    for assignment in assignments:
        examination = assignment.examination
        exam_slots = ExaminationSlot.query.filter_by(
            examination_id=examination.id, examiner_id=examiner.id
        ).all()

        slot_dates = [slot.date for slot in exam_slots]
        date_range = '-'
        if slot_dates:
            date_range = f'{min(slot_dates).isoformat()} to {max(slot_dates).isoformat()}'

        examinations.append({
            'id': examination.id,
            'examination_name': examination.examination_name,
            'course_code': examination.course.course_code,
            'course_name': examination.course.course_name,
            'examination_type': examination.examination_type,
            'duration': examination.duration,
            'maximum_marks': examination.maximum_marks,
            'status': examination.status,
            'date_range': date_range,
            'slot_creation_start': examination.slot_creation_start.isoformat() if examination.slot_creation_start else None,
            'slot_creation_end': examination.slot_creation_end.isoformat() if examination.slot_creation_end else None,
            'slot_booking_start': examination.slot_booking_start.isoformat() if examination.slot_booking_start else None,
            'slot_booking_end': examination.slot_booking_end.isoformat() if examination.slot_booking_end else None,
            'slot_count': len(exam_slots)
        })

    return {'examinations': examinations}, 200


@examiner_bp.get('/slots')
@auth_required('token')
@roles_required('examiner')
def get_examiner_slots():
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    slots = ExaminationSlot.query.filter_by(examiner_id=examiner.id).order_by(
        ExaminationSlot.date, ExaminationSlot.start_time
    ).all()

    now = datetime.now()
    slot_list = []
    for slot in slots:
        booked_count = get_booked_count(slot.id)
        exam = slot.examination
        can_edit = (
            slot.status not in ('Cancelled', 'Completed')
            and booked_count == 0
            and exam.status in ('Draft', 'Slot Creation')
            and exam.slot_booking_start is not None
            and now < exam.slot_booking_start
        )
        slot_list.append({
            'id': slot.id,
            'examination_id': slot.examination_id,
            'examination_name': exam.examination_name,
            'course_code': exam.course.course_code,
            'date': slot.date.isoformat(),
            'start_time': slot.start_time.strftime('%H:%M'),
            'end_time': slot.end_time.strftime('%H:%M'),
            'capacity': slot.maximum_student_capacity,
            'available_seats': slot.available_seats,
            'booked_count': booked_count,
            'status': 'Full' if slot.status != 'Cancelled' and slot.available_seats <= 0 else slot.status,
            'meeting_link': slot.meeting_link,
            'can_edit': can_edit
        })

    return {'slots': slot_list}, 200


@examiner_bp.get('/slots/<int:slot_id>/students')
@auth_required('token')
@roles_required('examiner')
def get_slot_students(slot_id):
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    slot = ExaminationSlot.query.filter_by(id=slot_id, examiner_id=examiner.id).first()
    if not slot:
        return {'message': 'Slot not found or not assigned to you.'}, 404

    bookings = Booking.query.filter(
        Booking.slot_id == slot.id, Booking.status != 'Cancelled'
    ).all()

    students = []
    for booking in bookings:
        student = booking.student
        evaluation = Evaluation.query.filter_by(booking_id=booking.id).first()

        students.append({
            'booking_id': booking.id,
            'student_id': student.id,
            'student_name': student.fullname,
            'registration_number': student.registration_number,
            'department': student.department,
            'semester': student.semester,
            'booking_status': booking.status,
            'evaluation_status': evaluation.status if evaluation else 'Pending',
            'total_marks': evaluation.total_marks if evaluation else None
        })

    return {
        'slot': {
            'id': slot.id,
            'examination_name': slot.examination.examination_name,
            'date': slot.date.isoformat(),
            'start_time': slot.start_time.strftime('%H:%M'),
            'end_time': slot.end_time.strftime('%H:%M')
        },
        'students': students
    }, 200


@examiner_bp.post('/slots')
@auth_required('token')
@roles_required('examiner')
def create_examiner_slot():
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    data = request.get_json(silent=True) or {}

    try:
        examination_id = int(data.get('examination_id'))
        capacity = int(data.get('capacity'))
        slot_date = date.fromisoformat(str(data.get('date') or ''))
        start_time = time.fromisoformat(str(data.get('start_time') or ''))
        end_time = time.fromisoformat(str(data.get('end_time') or ''))
    except (TypeError, ValueError):
        return {'message': 'Enter a valid examination, date, time, and capacity.'}, 400

    if capacity < 1:
        return {'message': 'Capacity must be greater than zero.'}, 400
    if start_time >= end_time:
        return {'message': 'End time must be later than start time.'}, 400

    examination = db.session.get(Examination, examination_id)
    if not examination:
        return {'message': 'Examination not found.'}, 404
    if examination.status != 'Slot Creation':
        return {'message': 'Slot creation is not open for this examination.'}, 400

    now = datetime.now()
    if now < examination.slot_creation_start or now > examination.slot_creation_end:
        return {'message': 'Current time is outside the slot creation period for this examination.'}, 400

    assignment = ExaminerAssignment.query.filter_by(
        examination_id=examination.id, examiner_id=examiner.id, status='active'
    ).first()
    if not assignment:
        return {'message': 'You are not assigned to this examination.'}, 403

    conflict = ExaminationSlot.query.filter(
        ExaminationSlot.examiner_id == examiner.id,
        ExaminationSlot.date == slot_date,
        ExaminationSlot.status != 'Cancelled',
        ExaminationSlot.start_time < end_time,
        ExaminationSlot.end_time > start_time
    ).first()
    if conflict:
        return {'message': 'You already have a slot during this time.'}, 409

    meeting_link = str(data.get('meeting_link') or '').strip()
    if len(meeting_link) > 500:
        return {'message': 'Meeting link must be 500 characters or fewer.'}, 400

    slot = ExaminationSlot(
        examination_id=examination.id,
        examiner_id=examiner.id,
        date=slot_date,
        start_time=start_time,
        end_time=end_time,
        maximum_student_capacity=capacity,
        available_seats=capacity,
        meeting_link=meeting_link or None,
        status='Available'
    )

    db.session.add(slot)
    db.session.commit()

    return {'message': 'Examination slot created successfully.', 'slot_id': slot.id}, 201


@examiner_bp.put('/slots/<int:slot_id>')
@auth_required('token')
@roles_required('examiner')
def update_examiner_slot(slot_id):
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    slot = ExaminationSlot.query.filter_by(id=slot_id, examiner_id=examiner.id).first()
    if not slot:
        return {'message': 'Slot not found or not assigned to you.'}, 404

    if slot.status in ('Cancelled', 'Completed'):
        return {'message': 'Cancelled or completed slots cannot be updated.'}, 400

    examination = slot.examination
    if examination.status not in ('Draft', 'Slot Creation') or datetime.now() >= examination.slot_booking_start:
        return {'message': 'Slots can only be updated before student booking begins.'}, 400

    if get_booked_count(slot.id) > 0:
        return {'message': 'Slots with active bookings cannot be updated.'}, 400

    data = request.get_json(silent=True) or {}
    try:
        capacity = int(data.get('capacity'))
        slot_date = date.fromisoformat(str(data.get('date') or ''))
        start_time = time.fromisoformat(str(data.get('start_time') or ''))
        end_time = time.fromisoformat(str(data.get('end_time') or ''))
    except (TypeError, ValueError):
        return {'message': 'Enter a valid date, time, and capacity.'}, 400

    if capacity < 1:
        return {'message': 'Capacity must be greater than zero.'}, 400
    if start_time >= end_time:
        return {'message': 'End time must be later than start time.'}, 400

    conflict = ExaminationSlot.query.filter(
        ExaminationSlot.examiner_id == examiner.id,
        ExaminationSlot.id != slot.id,
        ExaminationSlot.date == slot_date,
        ExaminationSlot.status != 'Cancelled',
        ExaminationSlot.start_time < end_time,
        ExaminationSlot.end_time > start_time
    ).first()
    if conflict:
        return {'message': 'You already have a slot during this time.'}, 409

    meeting_link = str(data.get('meeting_link') or '').strip()
    if len(meeting_link) > 500:
        return {'message': 'Meeting link must be 500 characters or fewer.'}, 400

    slot.date = slot_date
    slot.start_time = start_time
    slot.end_time = end_time
    slot.maximum_student_capacity = capacity
    slot.available_seats = capacity
    slot.meeting_link = meeting_link or None
    slot.status = 'Available'

    db.session.commit()
    return {'message': 'Examination slot updated successfully.'}, 200


@examiner_bp.delete('/slots/<int:slot_id>')
@auth_required('token')
@roles_required('examiner')
def delete_examiner_slot(slot_id):
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    slot = ExaminationSlot.query.filter_by(id=slot_id, examiner_id=examiner.id).first()
    if not slot:
        return {'message': 'Slot not found or not assigned to you.'}, 404

    examination = slot.examination
    if examination.status not in ('Draft', 'Slot Creation') or datetime.now() >= examination.slot_booking_start:
        return {'message': 'Slots can only be removed before student booking begins.'}, 400

    if get_booked_count(slot.id) > 0:
        return {'message': 'Slots with active bookings cannot be removed.'}, 400

    if Booking.query.filter_by(slot_id=slot.id).first():
        slot.status = 'Cancelled'
    else:
        db.session.delete(slot)

    db.session.commit()
    return {'message': 'Examination slot removed successfully.'}, 200


@examiner_bp.patch('/examinations/<int:examination_id>/complete')
@auth_required('token')
@roles_required('examiner')
def mark_examination_completed(examination_id):
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    examination = db.session.get(Examination, examination_id)
    if not examination:
        return {'message': 'Examination not found.'}, 404

    assignment = ExaminerAssignment.query.filter_by(
        examination_id=examination.id, examiner_id=examiner.id, status='active'
    ).first()
    if not assignment:
        return {'message': 'You are not assigned to this examination.'}, 403

    if examination.status == 'Completed':
        return {'message': 'This examination is already completed.'}, 400

    examination.status = 'Completed'

    exam_slots = ExaminationSlot.query.filter_by(
        examination_id=examination.id
    ).filter(ExaminationSlot.status != 'Cancelled').all()

    for slot in exam_slots:
        slot.status = 'Completed'

    db.session.commit()
    return {'message': 'Examination marked as completed successfully.'}, 200


@examiner_bp.get('/bookings')
@auth_required('token')
@roles_required('examiner')
def get_examiner_bookings():
    examiner = get_current_examiner()

    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    bookings = db.session.query(Booking).join(
        ExaminationSlot,
        Booking.slot_id == ExaminationSlot.id
    ).filter(
        ExaminationSlot.examiner_id == examiner.id,
        Booking.status != 'Cancelled'
    ).order_by(
        ExaminationSlot.date.desc(),
        ExaminationSlot.start_time.desc()
    ).all()

    students = []

    for booking in bookings:
        slot = booking.slot
        student = booking.student
        evaluation = Evaluation.query.filter_by(
            booking_id=booking.id
        ).first()

        students.append({
            'booking_id': booking.id,
            'student_id': student.id,
            'student_name': student.fullname,
            'registration_number': student.registration_number,
            'slot': (
                f'{slot.date.isoformat()} '
                f'{slot.start_time.strftime("%H:%M")}-'
                f'{slot.end_time.strftime("%H:%M")}'
            ),
            'slot_date': slot.date.isoformat(),
            'start_time': slot.start_time.strftime('%H:%M'),
            'end_time': slot.end_time.strftime('%H:%M'),
            'examination_name': slot.examination.examination_name,
            'booking_status': booking.status,
            'evaluation_status': (
                evaluation.status if evaluation else 'Pending'
            ),
            'results_published': slot.examination.results_published,
            'total_marks': evaluation.total_marks if evaluation else None
        })

    return {
        'students': students
    }, 200

@examiner_bp.get('/profile')
@auth_required('token')
@roles_required('examiner')
def get_examiner_profile():

    examiner = get_current_examiner()

    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    return {
        'profile': {
            'id': examiner.id,
            'fullname': examiner.fullname,
            'employee_id': examiner.employee_id,
            'email': current_user.email,
            'department': examiner.department,
            'designation': examiner.designation
        }
    }, 200


@examiner_bp.get('/bookings/<int:booking_id>/evaluation')
@auth_required('token')
@roles_required('examiner')
def get_booking_evaluation(booking_id):
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    booking = db.session.get(Booking, booking_id)
    if not booking:
        return {'message': 'Booking not found.'}, 404

    if booking.slot.examiner_id != examiner.id:
        return {'message': 'You are only allowed to evaluate students booked in your slots.'}, 403

    if booking.status == 'Cancelled':
        return {'message': 'Cancelled bookings cannot be evaluated.'}, 400

    examination = booking.examination
    student = booking.student
    rubrics = ExaminationRubric.query.filter_by(
        examination_id=examination.id
    ).order_by(ExaminationRubric.id).all()

    evaluation = Evaluation.query.filter_by(booking_id=booking.id).first()
    existing_marks = {}
    if evaluation:
        for mark in evaluation.rubric_marks:
            existing_marks[mark.rubric_id] = mark.marks_obtained

    return {
        'booking': {
            'booking_id': booking.id,
            'status': booking.status,
            'slot_date': booking.slot.date.isoformat(),
            'start_time': booking.slot.start_time.strftime('%H:%M'),
            'end_time': booking.slot.end_time.strftime('%H:%M')
        },
        'student': {
            'id': student.id,
            'fullname': student.fullname,
            'registration_number': student.registration_number,
            'department': student.department,
            'semester': student.semester
        },
        'examination': {
            'id': examination.id,
            'examination_name': examination.examination_name,
            'examination_type': examination.examination_type,
            'course_code': examination.course.course_code,
            'course_name': examination.course.course_name,
            'maximum_marks': examination.maximum_marks,
            'results_published': examination.results_published
        },
        'rubrics': [
            {
                'id': rubric.id,
                'criterion_name': rubric.criterion_name,
                'maximum_marks': rubric.maximum_marks,
                'weightage': rubric.weightage,
                'description': rubric.description,
                'marks_obtained': existing_marks.get(rubric.id, 0)
            }
            for rubric in rubrics
        ],
        'evaluation': {
            'id': evaluation.id,
            'total_marks': evaluation.total_marks,
            'remarks': evaluation.remarks,
            'status': evaluation.status
        } if evaluation else None
    }, 200


@examiner_bp.post('/bookings/<int:booking_id>/evaluation')
@auth_required('token')
@roles_required('examiner')
def submit_booking_evaluation(booking_id):
    examiner = get_current_examiner()
    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    booking = db.session.get(Booking, booking_id)
    if not booking:
        return {'message': 'Booking not found.'}, 404

    if booking.slot.examiner_id != examiner.id:
        return {'message': 'You are only allowed to evaluate students booked in your slots.'}, 403

    if booking.status == 'Cancelled':
        return {'message': 'Cancelled bookings cannot be evaluated.'}, 400

    examination = booking.examination
    if examination.results_published:
        return {'message': 'Results are already published for this examination.'}, 400

    data = request.get_json(silent=True) or {}
    remarks = str(data.get('remarks') or '').strip()

    rubrics = ExaminationRubric.query.filter_by(
        examination_id=examination.id
    ).order_by(ExaminationRubric.id).all()

    marks_to_save = []
    if rubrics:
        raw_marks = data.get('rubric_marks')
        if not isinstance(raw_marks, list):
            return {'message': 'Rubric marks must be provided.'}, 400

        submitted_map = {}
        for item in raw_marks:
            try:
                rubric_id = int(item.get('rubric_id'))
                obtained = float(item.get('marks_obtained'))
            except (TypeError, ValueError, AttributeError):
                return {'message': 'Enter valid numeric marks for each rubric criterion.'}, 400
            submitted_map[rubric_id] = obtained

        total_marks = 0.0
        for rubric in rubrics:
            if rubric.id not in submitted_map:
                return {'message': f'Marks for "{rubric.criterion_name}" are required.'}, 400
            obtained = submitted_map[rubric.id]
            if obtained < 0 or obtained > rubric.maximum_marks:
                return {
                    'message': f'Marks for "{rubric.criterion_name}" must be between 0 and {rubric.maximum_marks}.'
                }, 400
            total_marks += obtained
            marks_to_save.append((rubric.id, obtained))

        total_marks = round(total_marks, 2)
        if total_marks > examination.maximum_marks:
            return {
                'message': f'Total marks ({total_marks}) cannot exceed examination maximum marks ({examination.maximum_marks}).'
            }, 400
    else:
        try:
            total_marks = float(data.get('total_marks'))
        except (TypeError, ValueError):
            return {'message': 'Enter valid total marks.'}, 400
        if total_marks < 0 or total_marks > examination.maximum_marks:
            return {
                'message': f'Total marks must be between 0 and {examination.maximum_marks}.'
            }, 400
        total_marks = round(total_marks, 2)

    evaluation = Evaluation.query.filter_by(booking_id=booking.id).first()
    if not evaluation:
        evaluation = Evaluation(
            booking_id=booking.id,
            student_id=booking.student_id,
            examiner_id=examiner.id
        )
        db.session.add(evaluation)

    evaluation.examiner_id = examiner.id
    evaluation.total_marks = total_marks
    evaluation.remarks = remarks or None
    evaluation.evaluation_date = datetime.utcnow()
    evaluation.status = 'Evaluated'
    db.session.flush()

    RubricMark.query.filter_by(evaluation_id=evaluation.id).delete()
    for rubric_id, obtained in marks_to_save:
        db.session.add(RubricMark(
            evaluation_id=evaluation.id,
            rubric_id=rubric_id,
            marks_obtained=obtained
        ))

    booking.status = 'Completed'
    db.session.add(BookingHistory(
        booking=booking,
        slot_id=booking.slot_id,
        status='Completed',
        details='Evaluation submitted.'
    ))
    db.session.commit()

    return {
        'message': 'Evaluation submitted successfully.',
        'evaluation': {
            'id': evaluation.id,
            'total_marks': evaluation.total_marks,
            'remarks': evaluation.remarks,
            'status': evaluation.status
        }
    }, 200


@examiner_bp.put('/profile')
@auth_required('token')
@roles_required('examiner')
def update_examiner_profile():

    examiner = get_current_examiner()

    if not examiner:
        return {'message': 'Examiner profile not found.'}, 404

    data = request.get_json(silent=True) or {}

    fullname = str(data.get('fullname') or '').strip()
    department = str(data.get('department') or '').strip()
    designation = str(data.get('designation') or '').strip()

    from services.validation import is_non_numeric_text

    if not fullname:
        return {'message': 'Full name is required.'}, 400
    if not is_non_numeric_text(fullname):
        return {'message': 'Full name cannot be numbers only.'}, 400

    if not department:
        return {'message': 'Department is required.'}, 400
    if not is_non_numeric_text(department):
        return {'message': 'Department cannot be numbers only.'}, 400

    if not designation:
        return {'message': 'Designation is required.'}, 400
    if not is_non_numeric_text(designation):
        return {'message': 'Designation cannot be numbers only.'}, 400

    examiner.fullname = fullname
    examiner.department = department
    examiner.designation = designation

    db.session.commit()

    return {
        'message': 'Profile updated successfully.',
        'profile': {
            'id': examiner.id,
            'fullname': examiner.fullname,
            'employee_id': examiner.employee_id,
            'email': current_user.email,
            'department': examiner.department,
            'designation': examiner.designation
        }
    }, 200


