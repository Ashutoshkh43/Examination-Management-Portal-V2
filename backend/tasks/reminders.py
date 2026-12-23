from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from celery_app import celery
from controllers.database import db

from models.models import (
    Booking,
    ExaminationSlot,
    ExaminationReminder
)

from services.email_service import send_email


@celery.task(name='tasks.reminders.send_exam_reminders')
def send_exam_reminders():

    # Find tomorrow's date using Indian time
    today = datetime.now(
        ZoneInfo('Asia/Kolkata')
    ).date()

    tomorrow = today + timedelta(days=1)

    # Find all booked students with slots tomorrow
    bookings = (
        Booking.query
        .join(
            ExaminationSlot,
            Booking.slot_id == ExaminationSlot.id
        )
        .filter(
            Booking.status == 'Booked',
            ExaminationSlot.date == tomorrow
        )
        .all()
    )

    sent = 0
    skipped = 0
    failed = 0

    for booking in bookings:

        # Check whether a reminder was already sent
        reminder = ExaminationReminder.query.filter_by(
            booking_id=booking.id,
            reminder_date=tomorrow
        ).first()

        if reminder and reminder.status == 'Sent':
            skipped += 1
            continue

        if not reminder:
            reminder = ExaminationReminder(
                booking_id=booking.id,
                reminder_date=tomorrow,
                status='Pending'
            )

            db.session.add(reminder)
            db.session.commit()

        try:
            student = booking.student
            examination = booking.examination
            slot = booking.slot

            recipient = student.user.email

            subject = (
                f"Reminder: {examination.examination_name} "
                f"Tomorrow"
            )

            body = f"""
Hello {student.fullname},

This is a reminder about your upcoming examination.

Examination: {examination.examination_name}
Date: {slot.date.strftime('%d-%m-%Y')}
Time: {slot.start_time.strftime('%I:%M %p')}
Course: {examination.course.course_name}

Please be prepared and join on time.

Regards,
Examination Management Portal
"""

            if slot.meeting_link:
                body += f"\nMeeting Link: {slot.meeting_link}\n"

            send_email(
                recipient=recipient,
                subject=subject,
                body=body
            )

            reminder.status = 'Sent'
            reminder.sent_at = datetime.utcnow()
            reminder.error_message = None

            db.session.commit()

            sent += 1

        except Exception as error:

            db.session.rollback()

            reminder = ExaminationReminder.query.filter_by(
                booking_id=booking.id,
                reminder_date=tomorrow
            ).first()

            if reminder:
                reminder.status = 'Failed'
                reminder.error_message = str(error)[:1000]
                db.session.commit()

            failed += 1

    return {
        'reminder_date': str(tomorrow),
        'total_bookings': len(bookings),
        'sent': sent,
        'skipped': skipped,
        'failed': failed
    }
