from django.core.management.base import BaseCommand

from notifications.reminders import (
    send_attendance_reminders,
    send_payment_reminders,
)


class Command(BaseCommand):
    help = "Send attendance and payment reminders (skips recent repeats)."

    def handle(self, *args, **options):
        attendance = send_attendance_reminders()
        payments = send_payment_reminders()
        self.stdout.write(
            self.style.SUCCESS(
                f"Sent {attendance} attendance and {payments} payment reminders"
            )
        )
