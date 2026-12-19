
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from evaluation.models import (
    Teacher,
    Subject,
    TeacherSubjectRequest,
    PaperAllocation,
    CheckingRecord,
    Allowance,
    Payment,
)


# =========================================================
# TEACHER LOGIN CHECK
# =========================================================

def get_logged_teacher(request):

    if not request.user.is_authenticated:
        return None

    return (
        Teacher.objects
        .filter(
            user=request.user,
            is_active=True
        )
        .select_related(
            "user",
            "department"
        )
        .first()
    )


def teacher_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect("teacher_login")

        teacher = get_logged_teacher(request)

        if not teacher:

            logout(request)

            messages.error(
                request,
                "Teacher profile not found or account is inactive."
            )

            return redirect("teacher_login")

        request.teacher = teacher

        return view_func(
            request,
            *args,
            **kwargs
        )

    return wrapper


# =========================================================
# TEACHER LOGIN
# =========================================================

def teacher_login(request):

    if request.user.is_authenticated:

        teacher = get_logged_teacher(request)

        if teacher:
            return redirect("teacher_dashboard")

    if request.method == "POST":

        username = request.POST.get(
            "username",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )

        if not username or not password:

            return render(
                request,
                "teacher_portal/login.html",
                {
                    "error":
                    "Please enter username and password."
                }
            )

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            teacher = (
                Teacher.objects
                .filter(
                    user=user,
                    is_active=True
                )
                .select_related(
                    "department"
                )
                .first()
            )

            if teacher:

                login(
                    request,
                    user
                )

                request.session["teacher_id"] = teacher.id

                messages.success(
                    request,
                    f"Welcome, {teacher.name}!"
                )

                return redirect(
                    "teacher_dashboard"
                )

            return render(
                request,
                "teacher_portal/login.html",
                {
                    "error":
                    "Teacher account not found or inactive."
                }
            )

        return render(
            request,
            "teacher_portal/login.html",
            {
                "error":
                "Invalid username or password."
            }
        )

    return render(
        request,
        "teacher_portal/login.html"
    )


# =========================================================
# TEACHER LOGOUT
# =========================================================

def teacher_logout(request):

    logout(request)

    messages.success(
        request,
        "You have been logged out successfully."
    )

    return redirect(
        "teacher_login"
    )


# =========================================================
# TEACHER DASHBOARD
# =========================================================

@teacher_required
def teacher_dashboard(request):

    teacher = request.teacher
    department = teacher.department

    # =====================================================
    # APPROVED SUBJECTS
    # =====================================================

    if department:

        approved_subjects = (
            teacher.subjects
            .filter(
                department=department
            )
            .select_related(
                "department"
            )
            .order_by(
                "course_type",
                "semester",
                "name"
            )
        )

    else:

        approved_subjects = Subject.objects.none()

    # =====================================================
    # PENDING SUBJECT REQUESTS
    # =====================================================

    if department:

        pending_requests = (
            TeacherSubjectRequest.objects
            .filter(
                teacher=teacher,
                status="PENDING",
                subject__department=department
            )
            .select_related(
                "subject",
                "subject__department"
            )
            .order_by(
                "-applied_at"
            )
        )

    else:

        pending_requests = TeacherSubjectRequest.objects.none()

    # =====================================================
    # PAPER ALLOCATIONS
    # =====================================================

    if department:

        allocations = (
            PaperAllocation.objects
            .filter(
                teacher=teacher,
                paper__subject__department=department
            )
            .select_related(
                "paper",
                "paper__subject",
                "paper__subject__department"
            )
            .order_by(
                "-allocated_at"
            )
        )

    else:

        allocations = PaperAllocation.objects.none()

    # =====================================================
    # TOTAL ALLOCATED
    # =====================================================

    total_allocated = sum(
        allocation.assigned_papers
        for allocation in allocations
    )

    # =====================================================
    # TOTAL CHECKED
    # =====================================================

    total_checked = sum(
        allocation.checked_papers
        for allocation in allocations
    )

    # =====================================================
    # TOTAL PENDING
    # =====================================================

    total_pending = max(
        total_allocated - total_checked,
        0
    )

    # =====================================================
    # TOTAL EARNED
    # =====================================================

    total_earned = (
        Allowance.objects
        .filter(
            teacher=teacher,
            status__in=[
                "APPROVED",
                "PAID"
            ]
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0.00")
    )

    # =====================================================
    # TOTAL PAID
    # =====================================================

    total_paid = (
        Payment.objects
        .filter(
            teacher=teacher,
            status="PAID"
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0.00")
    )

    context = {

        "teacher": teacher,

        "department": department,

        "approved_subjects": approved_subjects,

        "subjects": approved_subjects,

        "pending_requests": pending_requests,

        "pending_subject_requests": pending_requests,

        "allocations": allocations,

        "total_allocated": total_allocated,

        "total_checked": total_checked,

        "total_pending": total_pending,

        "total_earned": total_earned,

        "total_paid": total_paid,

        "approved_subject_count":
            approved_subjects.count(),

        "pending_request_count":
            pending_requests.count(),

        "allocation_count":
            allocations.count(),
    }

    return render(
        request,
        "teacher_portal/dashboard.html",
        context
    )


# =========================================================
# TEACHER SUBJECTS
# =========================================================

@teacher_required
def teacher_subjects(request):

    teacher = request.teacher
    department = teacher.department

    # =====================================================
    # DEPARTMENT SUBJECTS
    # =====================================================

    if department:

        subjects = (
            Subject.objects
            .filter(
                department=department
            )
            .select_related(
                "department"
            )
            .order_by(
                "course_type",
                "semester",
                "name"
            )
        )

    else:

        subjects = Subject.objects.none()

    # =====================================================
    # EXISTING REQUEST STATUS
    # =====================================================

    request_map = {}

    teacher_requests = (
        TeacherSubjectRequest.objects
        .filter(
            teacher=teacher,
            subject__department=department
        )
        .values(
            "subject_id",
            "status"
        )
    )

    for item in teacher_requests:

        request_map[item["subject_id"]] = item["status"]

    # =====================================================
    # APPROVED SUBJECTS
    # =====================================================

    approved_subject_ids = set(
        teacher.subjects
        .filter(
            department=department
        )
        .values_list(
            "id",
            flat=True
        )
    )

    # =====================================================
    # ADD REQUEST STATUS TO EACH SUBJECT
    # =====================================================

    for subject in subjects:

        if subject.id in approved_subject_ids:

            subject.request_status = "APPROVED"

        else:

            subject.request_status = request_map.get(
                subject.id,
                ""
            )

    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "teacher": teacher,

        "department": department,

        "subjects": subjects,

    }

    return render(
        request,
        "teacher_portal/subjects.html",
        context
    )

# =========================================================
# APPLY FOR SUBJECT
# =========================================================

@teacher_required
@require_POST
def apply_subject(
    request,
    subject_id
):

    teacher = request.teacher
    department = teacher.department

    # =====================================================
    # DEPARTMENT REQUIRED
    # =====================================================

    if not department:

        messages.error(
            request,
            "Your department is not assigned. "
            "Please contact Admin."
        )

        return redirect(
            "teacher_subjects"
        )

    # =====================================================
    # SUBJECT MUST BELONG TO SAME DEPARTMENT
    # =====================================================

    subject = get_object_or_404(
        Subject,
        id=subject_id,
        department=department
    )

    # =====================================================
    # ALREADY APPROVED
    # =====================================================

    if teacher.subjects.filter(
        id=subject.id
    ).exists():

        messages.info(
            request,
            f"You are already approved for {subject.name}."
        )

        return redirect(
            "teacher_subjects"
        )

    # =====================================================
    # EXISTING REQUEST
    # =====================================================

    subject_request = (
        TeacherSubjectRequest.objects
        .filter(
            teacher=teacher,
            subject=subject
        )
        .first()
    )

    if subject_request:

        # -------------------------------------------------
        # PENDING
        # -------------------------------------------------

        if subject_request.status == "PENDING":

            messages.info(
                request,
                f"Your request for {subject.name} "
                f"is already pending."
            )

            return redirect(
                "teacher_subjects"
            )

        # -------------------------------------------------
        # REJECTED → APPLY AGAIN
        # -------------------------------------------------

        if subject_request.status == "REJECTED":

            subject_request.status = "PENDING"

            subject_request.applied_at = timezone.now()

            subject_request.approved_at = None

            subject_request.rejected_at = None

            subject_request.admin_remark = ""

            subject_request.save(
                update_fields=[
                    "status",
                    "applied_at",
                    "approved_at",
                    "rejected_at",
                    "admin_remark"
                ]
            )

            messages.success(
                request,
                f"Application for {subject.name} "
                f"submitted again."
            )

            return redirect(
                "teacher_requests"
            )

        # -------------------------------------------------
        # APPROVED
        # -------------------------------------------------

        if subject_request.status == "APPROVED":

            messages.info(
                request,
                f"You are already approved for {subject.name}."
            )

            return redirect(
                "teacher_subjects"
            )

    # =====================================================
    # CREATE NEW REQUEST
    # =====================================================

    TeacherSubjectRequest.objects.create(
        teacher=teacher,
        subject=subject,
        status="PENDING",
        applied_at=timezone.now()
    )

    messages.success(
        request,
        f"Application for {subject.name} "
        f"submitted successfully."
    )

    return redirect(
        "teacher_requests"
    )


# =========================================================
# TEACHER SUBJECT REQUESTS
# =========================================================
# =========================================================
# TEACHER SUBJECT REQUESTS
# =========================================================

@teacher_required
def teacher_requests(request):

    teacher = request.teacher
    department = teacher.department

    # =====================================================
    # SHOW ALL REQUESTS OF LOGGED-IN TEACHER'S DEPARTMENT
    # =====================================================

    if department:

        requests = (
            TeacherSubjectRequest.objects
            .filter(
                subject__department=department
            )
            .select_related(
                "teacher",
                "subject",
                "subject__department"
            )
            .order_by(
                "-applied_at"
            )
        )

    else:

        requests = TeacherSubjectRequest.objects.none()

    # =====================================================
    # REQUEST COUNTS
    # =====================================================

    pending_count = requests.filter(
        status="PENDING"
    ).count()

    approved_count = requests.filter(
        status="APPROVED"
    ).count()

    rejected_count = requests.filter(
        status="REJECTED"
    ).count()

    total_requests = requests.count()

    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "teacher": teacher,

        "department": department,

        "requests": requests,

        "subject_requests": requests,

        "total_requests": total_requests,

        "pending_count": pending_count,

        "approved_count": approved_count,

        "rejected_count": rejected_count,
    }

    return render(
        request,
        "teacher_portal/requests.html",
        context
    )

# =========================================================
# TEACHER ALLOCATIONS
# =========================================================

@teacher_required
def teacher_allocations(request):

    teacher = request.teacher
    department = teacher.department

    if department:

        allocations = (
            PaperAllocation.objects
            .filter(
                teacher=teacher,
                paper__subject__department=department
            )
            .select_related(
                "paper",
                "paper__subject",
                "paper__subject__department",
                "teacher"
            )
            .order_by(
                "-allocated_at"
            )
        )

    else:

        allocations = PaperAllocation.objects.none()

    context = {

        "teacher":
            teacher,

        "department":
            department,

        "allocations":
            allocations,
    }

    return render(
        request,
        "teacher_portal/allocations.html",
        context
    )


# =========================================================
# CHECKING PAGE
# =========================================================

@teacher_required
def teacher_checking(
    request,
    allocation_id
):

    teacher = request.teacher
    department = teacher.department

    allocation = get_object_or_404(
        PaperAllocation.objects.select_related(
            "paper",
            "paper__subject",
            "paper__subject__department",
            "teacher"
        ),
        id=allocation_id,
        teacher=teacher,
        paper__subject__department=department
    )

    context = {

        "teacher":
            teacher,

        "department":
            department,

        "allocation":
            allocation,
    }

    return render(
        request,
        "teacher_portal/checking.html",
        context
    )


# =========================================================
# UPDATE TEACHER CHECKING
# =========================================================

@teacher_required
@require_POST
def update_teacher_checking(
    request,
    allocation_id
):

    teacher = request.teacher
    department = teacher.department

    allocation = get_object_or_404(
        PaperAllocation.objects.select_related(
            "paper",
            "paper__subject",
            "paper__subject__department"
        ),
        id=allocation_id,
        teacher=teacher,
        paper__subject__department=department
    )

    checked_value = request.POST.get(
        "checked_papers",
        ""
    ).strip()

    # =====================================================
    # VALIDATE NUMBER
    # =====================================================

    try:

        checked_papers = int(
            checked_value
        )

    except (TypeError, ValueError):

        messages.error(
            request,
            "Please enter a valid number of checked papers."
        )

        return redirect(
            "teacher_checking",
            allocation_id=allocation.id
        )

    # =====================================================
    # NEGATIVE CHECK
    # =====================================================

    if checked_papers < 0:

        messages.error(
            request,
            "Checked papers cannot be negative."
        )

        return redirect(
            "teacher_checking",
            allocation_id=allocation.id
        )

    # =====================================================
    # ASSIGNED PAPERS CHECK
    # =====================================================

    if allocation.assigned_papers <= 0:

        messages.error(
            request,
            "This allocation has no assigned papers."
        )

        return redirect(
            "teacher_checking",
            allocation_id=allocation.id
        )

    # =====================================================
    # CHECKED > ASSIGNED
    # =====================================================

    if checked_papers > allocation.assigned_papers:

        messages.error(
            request,
            f"Checked papers cannot be more than "
            f"{allocation.assigned_papers}."
        )

        return redirect(
            "teacher_checking",
            allocation_id=allocation.id
        )

    # =====================================================
    # SAVE
    # =====================================================

    with transaction.atomic():

        allocation.checked_papers = checked_papers

        if checked_papers > 0:

            allocation.status = "IN_PROGRESS"

        else:

            allocation.status = "ALLOCATED"

        allocation.save(
            update_fields=[
                "checked_papers",
                "status"
            ]
        )

        checking_record, created = (
            CheckingRecord.objects.get_or_create(
                allocation=allocation
            )
        )

        checking_record.checked_papers = checked_papers

        checking_record.submitted = False

        checking_record.submitted_at = None

        checking_record.admin_verified = False

        checking_record.updated_at = timezone.now()

        checking_record.save()

    messages.success(
        request,
        f"Checking progress updated: "
        f"{checked_papers}/"
        f"{allocation.assigned_papers} papers."
    )

    return redirect(
        "teacher_checking",
        allocation_id=allocation.id
    )


# =========================================================
# SUBMIT CHECKING
# =========================================================

@teacher_required
@require_POST
def submit_checking(
    request,
    allocation_id
):

    teacher = request.teacher
    department = teacher.department

    allocation = get_object_or_404(
        PaperAllocation.objects.select_related(
            "paper",
            "paper__subject",
            "paper__subject__department"
        ),
        id=allocation_id,
        teacher=teacher,
        paper__subject__department=department
    )

    # =====================================================
    # ASSIGNED PAPERS CHECK
    # =====================================================

    if allocation.assigned_papers <= 0:

        messages.error(
            request,
            "No papers are assigned to this allocation."
        )

        return redirect(
            "teacher_checking",
            allocation_id=allocation.id
        )

    # =====================================================
    # ALL PAPERS MUST BE CHECKED
    # =====================================================

    if (
        allocation.checked_papers
        <
        allocation.assigned_papers
    ):

        pending = (
            allocation.assigned_papers
            -
            allocation.checked_papers
        )

        messages.error(
            request,
            f"{pending} paper(s) are still pending."
        )

        return redirect(
            "teacher_checking",
            allocation_id=allocation.id
        )

    # =====================================================
    # SUBMIT
    # =====================================================

    with transaction.atomic():

        now = timezone.now()

        allocation.status = "SUBMITTED"

        allocation.submitted_at = now

        allocation.save(
            update_fields=[
                "status",
                "submitted_at"
            ]
        )

        checking_record, created = (
            CheckingRecord.objects.get_or_create(
                allocation=allocation
            )
        )

        checking_record.checked_papers = (
            allocation.checked_papers
        )

        checking_record.submitted = True

        checking_record.submitted_at = now

        checking_record.updated_at = now

        checking_record.admin_verified = False

        checking_record.verification_remark = ""

        checking_record.save()

    messages.success(
        request,
        "Paper checking submitted successfully. "
        "Waiting for Admin verification."
    )

    return redirect(
        "teacher_allocations"
    )


# =========================================================
# TEACHER PAYMENTS
# =========================================================

@teacher_required
def teacher_payments(request):

    teacher = request.teacher

    # =====================================================
    # ONLY LOGGED-IN TEACHER'S PAYMENTS
    # =====================================================

    payments = (
        Payment.objects
        .filter(
            teacher=teacher
        )
        .select_related(
            "allowance",
            "allowance__allocation",
            "allowance__allocation__paper",
            "allowance__allocation__paper__subject"
        )
        .order_by(
            "-created_at"
        )
    )

    # =====================================================
    # TOTAL PAID
    # =====================================================

    total_paid = (
        payments
        .filter(
            status="PAID"
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0.00")
    )

    # =====================================================
    # TOTAL PENDING
    # =====================================================

    total_pending = (
        payments
        .filter(
            status="PENDING"
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0.00")
    )

    # =====================================================
    # TOTAL PAYMENTS
    # =====================================================

    total_payments = payments.count()

    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "teacher":
            teacher,

        "payments":
            payments,

        "total_paid":
            total_paid,

        "total_pending":
            total_pending,

        "total_payments":
            total_payments,

        "rate_per_paper":
            Decimal("6.00"),
    }

    return render(
        request,
        "teacher_portal/payments.html",
        context
    )



