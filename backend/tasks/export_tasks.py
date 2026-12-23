import csv
import os
from datetime import datetime

from flask import current_app

from celery_app import celery
from controllers.database import db
from models.models import (
    BackgroundJob,
    Booking,
    Course,
    Evaluation,
    Examination,
    ExaminationSlot,
    Student,
)


@celery.task(name='tasks.export_tasks.export_examination_records_csv')
def export_examination_records_csv(job_id):
    job = BackgroundJob.query.get(job_id)
    if not job:
        return {'error': f'BackgroundJob {job_id} not found'}

    job.status = 'Processing'
    db.session.commit()

    try:
        exports_dir = os.path.join(current_app.instance_path, 'exports')
        os.makedirs(exports_dir, exist_ok=True)
        filename = f'examination_records_job_{job_id}.csv'
        file_path = os.path.join(exports_dir, filename)

        bookings = Booking.query.order_by(Booking.booking_date.desc()).all()

        with open(file_path, mode='w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                'Booking ID',
                'Student Name',
                'Student Email',
                'Course Name',
                'Examination Name',
                'Examination Type',
                'Examination Status',
                'Slot Date',
                'Slot Start Time',
                'Booking Status',
                'Booking Date',
                'Evaluation Status',
                'Total Marks',
                'Maximum Marks',
                'Remarks',
                'Results Published',
                'History Events',
            ])

            for booking in bookings:
                student = booking.student
                student_email = student.user.email if student and student.user else ''
                exam = booking.examination
                course_name = exam.course.course_name if exam and exam.course else ''
                slot = booking.slot
                evaluation = booking.evaluation
                history_count = len(booking.history) if booking.history else 0

                writer.writerow([
                    booking.id,
                    student.fullname if student else '',
                    student_email,
                    course_name,
                    exam.examination_name if exam else '',
                    exam.examination_type if exam else '',
                    exam.status if exam else '',
                    slot.date.strftime('%Y-%m-%d') if slot and slot.date else '',
                    slot.start_time.strftime('%H:%M') if slot and slot.start_time else '',
                    booking.status,
                    booking.booking_date.strftime('%Y-%m-%d %H:%M') if booking.booking_date else '',
                    evaluation.status if evaluation else 'Not Evaluated',
                    evaluation.total_marks if evaluation and evaluation.total_marks is not None else '',
                    exam.maximum_marks if exam else '',
                    evaluation.remarks if evaluation and evaluation.remarks else '',
                    'Yes' if exam and exam.results_published else 'No',
                    history_count,
                ])

        job.status = 'Completed'
        job.file_path = file_path
        job.completed_at = datetime.utcnow()
        job.error_message = None
        db.session.commit()

        return {'job_id': job.id, 'status': 'Completed', 'file_path': file_path}

    except Exception as exc:
        db.session.rollback()
        job = BackgroundJob.query.get(job_id)
        if job:
            job.status = 'Failed'
            job.error_message = str(exc)[:1000]
            db.session.commit()
        raise
