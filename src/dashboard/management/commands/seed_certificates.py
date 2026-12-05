import math
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from batches.models import Batch
from certificates.models import Certificate


class Command(BaseCommand):
    help = "Complete a few batches and issue certificates to some of their students."

    def handle(self, *args, **options):
        today = timezone.localdate()
        completed = Batch.Status.COMPLETED

        # 1. Certificates only belong to completed batches.
        removed, _ = Certificate.objects.exclude(batch__status=completed).delete()

        # 2. Make sure at least 4 batches with students are completed.
        done = list(
            Batch.objects.filter(status=completed, students__isnull=False)
            .distinct()
            .select_related("course")
        )
        if len(done) < 4:
            candidates = (
                Batch.objects.exclude(status=completed)
                .filter(students__isnull=False)
                .distinct()
                .select_related("course")
            )
            weekend = [b for b in candidates if "weekend" in b.name.lower()]
            others = [b for b in candidates if b not in weekend]
            for batch in (weekend + others)[: 4 - len(done)]:
                end = today - timedelta(days=5)
                batch.status = completed
                batch.end_date = end
                batch.start_date = end - timedelta(
                    weeks=batch.course.duration_weeks or 8
                )
                batch.save()
                done.append(batch)
                self.stdout.write(f"Marked {batch.batch_code} as completed.")

        # 3. Issue certificates to about 60% of each completed batch.
        issued = 0
        for batch in done:
            students = list(batch.students.order_by("id"))
            take = math.ceil(len(students) * 0.6)
            issue_date = min(
                (batch.end_date or today - timedelta(days=5)) + timedelta(days=3),
                today,
            )
            for student in students[:take]:
                _, created = Certificate.objects.get_or_create(
                    student=student,
                    batch=batch,
                    defaults={"issued_on": issue_date},
                )
                issued += int(created)

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {len(done)} completed batch(es), {issued} certificate(s) "
                f"issued, {removed} removed from non-completed batches."
            )
        )