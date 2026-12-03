from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse

from assignments.models import Assignment, Submission
from certificates.models import Certificate
from payments.models import Payment
from projects.models import Project, ProjectSubmission

from .models import Notification


def _send(users, message, link=""):
    Notification.objects.bulk_create(
        [Notification(user=u, message=message[:255], link=link) for u in users if u]
    )


def _student_users(batch):
    return [s.user for s in batch.students.select_related("user")]


def _name(student):
    return student.user.get_full_name() or student.user.username


@receiver(post_save, sender=Assignment)
def assignment_posted(sender, instance, created, **kwargs):
    if created:
        _send(
            _student_users(instance.batch),
            f"New assignment: {instance.title}",
            reverse("assignment_detail", args=[instance.pk]),
        )


@receiver(post_save, sender=Submission)
def assignment_submission_changed(sender, instance, created, **kwargs):
    a = instance.assignment
    link = reverse("assignment_detail", args=[a.pk])
    if instance.marks is None:
        trainer = a.batch.trainer
        if trainer:
            _send(
                [trainer.user], f"{_name(instance.student)} submitted: {a.title}", link
            )
    else:
        _send(
            [instance.student.user],
            f"Marks posted for {a.title}: {instance.marks}/{a.max_marks}",
            link,
        )


@receiver(post_save, sender=Project)
def project_posted(sender, instance, created, **kwargs):
    if created:
        _send(
            _student_users(instance.batch),
            f"New project: {instance.title}",
            reverse("project_detail", args=[instance.pk]),
        )


@receiver(post_save, sender=ProjectSubmission)
def project_submission_changed(sender, instance, created, **kwargs):
    p = instance.project
    link = reverse("project_detail", args=[p.pk])
    if instance.status == ProjectSubmission.Status.SUBMITTED:
        trainer = p.batch.trainer
        if trainer:
            _send(
                [trainer.user],
                f"{_name(instance.student)} submitted project: {p.title}",
                link,
            )
    elif instance.status == ProjectSubmission.Status.APPROVED:
        _send([instance.student.user], f"Your project was approved: {p.title}", link)
    elif instance.status == ProjectSubmission.Status.CHANGES:
        _send(
            [instance.student.user],
            f"Changes requested on your project: {p.title}",
            link,
        )


@receiver(post_save, sender=Certificate)
def certificate_issued(sender, instance, created, **kwargs):
    if created:
        _send(
            [instance.student.user],
            f"Your certificate for {instance.batch.course.title} has been issued",
            reverse("my_certificates"),
        )


@receiver(post_save, sender=Payment)
def payment_recorded(sender, instance, created, **kwargs):
    if created:
        _send(
            [instance.student.user],
            f"Payment of ₹{instance.amount} received",
            reverse("my_payments"),
        )
