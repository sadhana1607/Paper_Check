from django.db import models

# Create your models here.
from django.conf import settings
from django.db import models

from evaluation.models import Teacher


class TeacherAccount(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_account"
    )

    teacher = models.OneToOneField(
        Teacher,
        on_delete=models.CASCADE,
        related_name="account"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.teacher.name