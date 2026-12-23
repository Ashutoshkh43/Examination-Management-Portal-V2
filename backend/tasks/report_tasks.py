import os
from calendar import monthrange
from datetime import datetime, date

from flask import current_app
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from celery_app import celery
from controllers.database import db
from models.models import (
    BackgroundJob,
    Examination,
    ExaminationSlot,
    Booking,
    ExaminerAssignment,
    Evaluation,
)


@celery.task(name='tasks.report_tasks.generate_monthly_report_pdf')
def generate_monthly_report_pdf(job_id, year, month):
    job = BackgroundJob.query.get(job_id)
    if not job:
        return {'error': f'BackgroundJob {job_id} not found'}

    job.status = 'Processing'
    db.session.commit()

    try:
        start_date = date(year, month, 1)
        end_date = date(year, month, monthrange(year, month)[1])

        slots = ExaminationSlot.query.filter(
            ExaminationSlot.date >= start_date,
            ExaminationSlot.date <= end_date,
        ).all()

        exam_ids = sorted({slot.examination_id for slot in slots})
        exams = Examination.query.filter(Examination.id.in_(exam_ids)).all() if exam_ids else []

        slot_ids = [slot.id for slot in slots]
        bookings = (
            Booking.query.filter(
                Booking.slot_id.in_(slot_ids),
                Booking.status != 'Cancelled',
            ).all()
            if slot_ids
            else []
        )
        participant_ids = {b.student_id for b in bookings}

        assignments = (
            ExaminerAssignment.query.filter(
                ExaminerAssignment.examination_id.in_(exam_ids),
                ExaminerAssignment.status == 'active',
            ).all()
            if exam_ids
            else []
        )
        examiner_ids = {a.examiner_id for a in assignments}

        completed_exams = sum(1 for e in exams if e.status == 'Completed')

        reports_dir = os.path.join(current_app.instance_path, 'reports')
        os.makedirs(reports_dir, exist_ok=True)
        filename = f'monthly_report_{year}_{month:02d}_job_{job_id}.pdf'
        file_path = os.path.join(reports_dir, filename)

        doc = SimpleDocTemplate(file_path, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f'Monthly Examination Report - {year}-{month:02d}', styles['Title']),
            Spacer(1, 12),
            Paragraph(f'Generated at: {datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}', styles['Normal']),
            Spacer(1, 12),
        ]

        summary_data = [
            ['Metric', 'Count'],
            ['Total Examinations', str(len(exams))],
            ['Completed Examinations', str(completed_exams)],
            ['Total Student Participants', str(len(participant_ids))],
            ['Total Examiners Involved', str(len(examiner_ids))],
            ['Total Active Bookings', str(len(bookings))],
        ]
        summary_table = Table(summary_data, colWidths=[260, 140])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 18))

        if exams:
            elements.append(Paragraph('Examination-wise Summary', styles['Heading2']))
            elements.append(Spacer(1, 8))
            exam_rows = [['Examination', 'Type', 'Status', 'Bookings', 'Evaluated']]
            for exam in exams:
                exam_bookings = [b for b in bookings if b.examination_id == exam.id]
                booking_ids = [b.id for b in exam_bookings]
                evaluated_count = (
                    Evaluation.query.filter(
                        Evaluation.booking_id.in_(booking_ids),
                        Evaluation.status.in_(['Submitted', 'Evaluated']),
                    ).count()
                    if booking_ids
                    else 0
                )
                exam_rows.append([
                    exam.examination_name[:35],
                    exam.examination_type,
                    exam.status,
                    str(len(exam_bookings)),
                    str(evaluated_count),
                ])

            exam_table = Table(exam_rows, colWidths=[170, 80, 90, 70, 70])
            exam_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#343a40')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('PADDING', (0, 0), (-1, -1), 5),
            ]))
            elements.append(exam_table)
        else:
            elements.append(Paragraph('No examinations scheduled in this month.', styles['Normal']))

        doc.build(elements)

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
