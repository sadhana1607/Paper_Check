from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone


# =========================================================
# 1. DEPARTMENT
# =========================================================

class Department(models.Model):

    COURSE_TYPE_CHOICES = [
        ('UG', 'UG'),
        ('PG', 'PG'),
    ]

    name = models.CharField(
        max_length=100
    )

    code = models.CharField(
        max_length=20,
        unique=True
    )

    course_type = models.CharField(
        max_length=2,
        choices=COURSE_TYPE_CHOICES,
        default='UG'
    )

    def __str__(self):
        return f"{self.code} - {self.name} ({self.course_type})"
# =========================================================
# 2. SUBJECT
# =========================================================
# Course Type:
# UG = Undergraduate -> Semester 1 to 6
# PG = Postgraduate  -> Semester 1 to 4
# =========================================================

class Subject(models.Model):

    COURSE_TYPE_CHOICES = [
        ("UG", "UG - Undergraduate"),
        ("PG", "PG - Postgraduate"),
    ]

    name = models.CharField(
        max_length=150
    )

    code = models.CharField(
        max_length=30,
        unique=True
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name="subjects"
    )

    course_type = models.CharField(
        max_length=2,
        choices=COURSE_TYPE_CHOICES,
        default="UG"
    )

    semester = models.PositiveIntegerField()

    max_marks = models.PositiveIntegerField(
        default=100
    )

    def clean(self):
        """
        UG -> Semester 1 to 6
        PG -> Semester 1 to 4
        """

        if self.course_type == "UG":
            if self.semester < 1 or self.semester > 6:
                raise ValidationError(
                    "UG course can have Semester 1 to Semester 6 only."
                )

        elif self.course_type == "PG":
            if self.semester < 1 or self.semester > 4:
                raise ValidationError(
                    "PG course can have Semester 1 to Semester 4 only."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.code} - {self.name} "
            f"({self.course_type} - Sem {self.semester})"
        )


# =========================================================
# 3. TEACHER
# =========================================================

class Teacher(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="teacher_profile"
    )

    name = models.CharField(
        max_length=120
    )

    employee_id = models.CharField(
        max_length=30,
        unique=True
    )

    email = models.EmailField(
        blank=True
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teachers"
    )

    # -----------------------------------------------------
    # APPROVED SUBJECTS
    # -----------------------------------------------------
    # Teacher ke woh subjects jinke liye Admin ne approval
    # de diya hai.
    #
    # Teacher directly yaha subject add nahi karega.
    # Teacher -> Apply
    # Admin -> Approve
    # System -> yaha subject add karega
    # -----------------------------------------------------

    subjects = models.ManyToManyField(
        Subject,
        blank=True,
        related_name="teachers"
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.employee_id} - {self.name}"


# =========================================================
# 4. TEACHER SUBJECT REQUEST
# =========================================================
# Teacher kisi subject ko teach/evaluate karne ke liye
# khud apply karega.
#
# Teacher:
#       Apply
#          ↓
#       PENDING
#
# Admin:
#       APPROVE / REJECT
#
# APPROVE hone ke baad subject Teacher.subjects me
# automatically add kiya jayega.
# =========================================================

class TeacherSubjectRequest(models.Model):

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    ]

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name="subject_requests"
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="teacher_requests"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    applied_at = models.DateTimeField(
        auto_now_add=True
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )

    rejected_at = models.DateTimeField(
        null=True,
        blank=True
    )

    admin_remark = models.TextField(
        blank=True,
        null=True
    )

    def approve(self, remark=""):
        """
        Admin approval:
        Request -> APPROVED
        Subject -> Teacher's approved subjects
        """

        self.status = "APPROVED"
        self.approved_at = timezone.now()
        self.rejected_at = None
        self.admin_remark = remark
        self.save()

        # Approved subject teacher ke subjects me add
        self.teacher.subjects.add(self.subject)

    def reject(self, remark=""):
        """
        Admin rejection:
        Request -> REJECTED
        """

        self.status = "REJECTED"
        self.rejected_at = timezone.now()
        self.approved_at = None
        self.admin_remark = remark
        self.save()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["teacher", "subject"],
                name="unique_teacher_subject_request"
            )
        ]

    def __str__(self):
        return (
            f"{self.teacher.name} - "
            f"{self.subject.name} - "
            f"{self.status}"
        )


# =========================================================
# 5. PAPER
# =========================================================
# Admin paper/exam create karega.
# =========================================================


class Paper(models.Model):

    PAPER_TYPE_CHOICES = [
        ("THEORY", "Theory"),
        ("PRACTICAL", "Practical"),
    ]

    EXAM_TYPE_CHOICES = [
        ("INTERNAL", "Internal Examination"),
        ("SEMESTER", "Semester Examination"),
        ("UNIVERSITY", "University Examination"),
        ("PRACTICAL", "Practical Examination"),
        ("OTHER", "Other"),
    ]

    COURSE_TYPE_CHOICES = [
        ("UG", "UG"),
        ("PG", "PG"),
    ]

    exam_name = models.CharField(
        max_length=150
    )

    paper_name = models.CharField(
        max_length=150
    )

    paper_code = models.CharField(
        max_length=50,
        unique=True
    )

    academic_year = models.CharField(
        max_length=20
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="papers"
    )

    semester = models.PositiveIntegerField()

    course_type = models.CharField(
        max_length=10,
        choices=COURSE_TYPE_CHOICES,
        default="UG"
    )

    paper_type = models.CharField(
        max_length=20,
        choices=PAPER_TYPE_CHOICES
    )

    exam_type = models.CharField(
        max_length=30,
        choices=EXAM_TYPE_CHOICES
    )

    total_marks = models.PositiveIntegerField()

    passing_marks = models.PositiveIntegerField()

    total_papers = models.PositiveIntegerField(
        default=0
    )

    exam_date = models.DateField(
        null=True,
        blank=True
    )

    checking_deadline = models.DateField(
        null=True,
        blank=True
    )

    uploaded_file = models.FileField(
        upload_to="question_papers/",
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def clean(self):

        if self.subject_id:

            if self.semester != self.subject.semester:
                raise ValidationError(
                    "Paper semester must match the subject semester."
                )

        if self.passing_marks > self.total_marks:
            raise ValidationError(
                "Passing marks cannot exceed total marks."
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.paper_name} - "
            f"{self.exam_name} - "
            f"{self.paper_code}"
        )
# =========================================================
# 6. PAPER ALLOCATION
# =========================================================
# Admin sirf APPROVED subject wale teacher ko paper
# allocate karega.
#
# Example:
#
# Teacher = Rahul
# Subject = Python
# Assigned = 100
# Rate = ₹6
# Deadline = 25-09-2026
# =========================================================

class PaperAllocation(models.Model):

    STATUS_CHOICES = [
        ("ALLOCATED", "Allocated"),
        ("IN_PROGRESS", "In Progress"),
        ("SUBMITTED", "Submitted"),
        ("VERIFICATION", "Verification"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("COMPLETED", "Completed"),
    ]

    paper = models.ForeignKey(
        Paper,
        on_delete=models.CASCADE,
        related_name="allocations"
    )

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name="paper_allocations"
    )

    assigned_papers = models.PositiveIntegerField(
        default=0
    )

    checked_papers = models.PositiveIntegerField(
        default=0
    )

    start_date = models.DateField(
        null=True,
        blank=True
    )

    deadline = models.DateField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="ALLOCATED"
    )

    allocated_at = models.DateTimeField(
        auto_now_add=True
    )

    submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )

    admin_remark = models.TextField(
        blank=True,
        null=True
    )

    def pending_papers(self):
        return max(
            self.assigned_papers - self.checked_papers,
            0
        )

    def allowance_amount(self):
        return self.checked_papers * 6

    def progress_percentage(self):

        if self.assigned_papers == 0:
            return 0

        return round(
            (self.checked_papers / self.assigned_papers) * 100,
            2
        )

    def is_deadline_passed(self):

        if not self.deadline:
            return False

        return timezone.localdate() > self.deadline

    def clean(self):

        if self.teacher_id and self.paper_id:

            # Teacher ke approved subjects check karo
            if not self.teacher.subjects.filter(
                id=self.paper.subject_id
            ).exists():

                raise ValidationError(
                    "This teacher is not approved for this subject."
                )

        if self.checked_papers > self.assigned_papers:

            raise ValidationError(
                "Checked papers cannot be greater than assigned papers."
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.teacher.name} - "
            f"{self.paper.subject.name} - "
            f"{self.assigned_papers} papers"
        )


# =========================================================
# 7. CHECKING RECORD
# =========================================================
# Teacher actual answer paper check karega.
# System checking count maintain karega.
# =========================================================

class CheckingRecord(models.Model):

    allocation = models.OneToOneField(
        PaperAllocation,
        on_delete=models.CASCADE,
        related_name="checking_record"
    )

    checked_papers = models.PositiveIntegerField(
        default=0
    )

    submitted = models.BooleanField(
        default=False
    )

    submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    admin_verified = models.BooleanField(
        default=False
    )

    verification_remark = models.TextField(
        blank=True,
        null=True
    )

    def pending_papers(self):

        return max(
            self.allocation.assigned_papers -
            self.checked_papers,
            0
        )

    def allowance_amount(self):

        return self.checked_papers * 6

    def __str__(self):

        return (
            f"{self.allocation.teacher.name} - "
            f"{self.checked_papers} checked"
        )


# =========================================================
# 8. ALLOWANCE
# =========================================================
# Rate:
# ₹6 per checked paper
#
# Example:
# 80 checked × ₹6 = ₹480
# =========================================================

class Allowance(models.Model):

    RATE_PER_PAPER = 6

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("PAID", "Paid"),
        ("REJECTED", "Rejected"),
    ]

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name="allowances"
    )

    allocation = models.ForeignKey(
        PaperAllocation,
        on_delete=models.CASCADE,
        related_name="allowances"
    )

    checked_papers = models.PositiveIntegerField(
        default=0
    )

    rate_per_paper = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=6
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    admin_remark = models.TextField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def calculate_amount(self):

        return (
            self.checked_papers *
            self.rate_per_paper
        )

    def save(self, *args, **kwargs):

        self.amount = self.calculate_amount()

        super().save(*args, **kwargs)

    def __str__(self):

        return (
            f"{self.teacher.name} - "
            f"₹{self.amount} - {self.status}"
        )


# =========================================================
# 9. PAYMENT HISTORY
# =========================================================

class Payment(models.Model):

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name="payments"
    )

    allowance = models.ForeignKey(
        Allowance,
        on_delete=models.CASCADE,
        related_name="payments"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    payment_date = models.DateField(
        null=True,
        blank=True
    )

    PAYMENT_STATUS = [
        ("PENDING", "Pending"),
        ("PAID", "Paid"),
    ]

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default="PENDING"
    )

    payment_reference = models.CharField(
        max_length=100,
        blank=True
    )

    payment_method = models.CharField(
        max_length=50,
        blank=True
    )

    remarks = models.TextField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        return (
            f"{self.teacher.name} - "
            f"₹{self.amount} - {self.status}"
        )