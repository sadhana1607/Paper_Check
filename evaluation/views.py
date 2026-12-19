

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_http_methods

import pandas as pd

from django.contrib import messages
from django.contrib.auth import get_user_model


from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from .models import (
    Department,
    Subject,
    Teacher,
    TeacherSubjectRequest,
    Paper,
    PaperAllocation,
    CheckingRecord,
    Allowance,
    Payment,
)


# =========================================================
# ADMIN LOGIN
# =========================================================

def admin_login(request):

    if request.user.is_authenticated and request.user.is_superuser:
        return redirect("dashboard")

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None and user.is_superuser:

            login(request, user)

            return redirect("dashboard")

        return render(
            request,
            "evaluation/admin_login.html",
            {
                "error": "Invalid Admin username or password."
            }
        )

    return render(
        request,
        "evaluation/admin_login.html"
    )


# =========================================================
# ADMIN LOGOUT
# =========================================================

@login_required
def admin_logout(request):

    logout(request)

    return redirect("admin_login")


# =========================================================
# ADMIN CHECK
# =========================================================

def admin_required(view_func):

    def wrapper(request, *args, **kwargs):

        if not request.user.is_authenticated:

            return redirect("admin_login")

        if not request.user.is_superuser:

            messages.error(
                request,
                "Only Admin can access this page."
            )

            return redirect("admin_login")

        return view_func(request, *args, **kwargs)

    return wrapper


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@admin_required
def dashboard(request):

    total_departments = Department.objects.count()

    total_subjects = Subject.objects.count()

    total_teachers = Teacher.objects.count()

    total_papers = Paper.objects.count()

    total_allocations = PaperAllocation.objects.count()

    total_checked = (
        PaperAllocation.objects.aggregate(
            total=Sum("checked_papers")
        )["total"] or 0
    )

    pending_requests = TeacherSubjectRequest.objects.filter(
        status="PENDING"
    ).count()

    pending_verification = PaperAllocation.objects.filter(
        status__in=["SUBMITTED", "VERIFICATION"]
    ).count()

    pending_allowances = Allowance.objects.filter(
        status="PENDING"
    ).count()

    total_allowance = (
        Allowance.objects.filter(
            status__in=["APPROVED", "PAID"]
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    total_paid = (
        Payment.objects.filter(
            status="PAID"
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    recent_requests = (
        TeacherSubjectRequest.objects
        .select_related(
            "teacher",
            "subject"
        )
        .order_by("-applied_at")[:5]
    )

    recent_allocations = (
        PaperAllocation.objects
        .select_related(
            "paper",
            "paper__subject",
            "teacher"
        )
        .order_by("-allocated_at")[:5]
    )

    context = {

        "total_departments": total_departments,

        "total_subjects": total_subjects,

        "total_teachers": total_teachers,

        "total_papers": total_papers,

        "total_allocations": total_allocations,

        "total_checked": total_checked,

        "pending_requests": pending_requests,

        "pending_verification": pending_verification,

        "pending_allowances": pending_allowances,

        "total_allowance": total_allowance,

        "total_paid": total_paid,

        "recent_requests": recent_requests,

        "recent_allocations": recent_allocations,
    }

    return render(
        request,
        "evaluation/dashboard.html",
        context
    )


# =========================================================
# DEPARTMENTS
# =========================================================

@admin_required
def departments(request):

    department_list = Department.objects.all().order_by("name")

    return render(
        request,
        "evaluation/departments.html",
        {
            "departments": department_list
        }
    )


# =========================================================
# ADD DEPARTMENT
# =========================================================

@login_required
def add_department(request):

    if request.method == "POST":

        name = request.POST.get("name")
        code = request.POST.get("code")
        course_type = request.POST.get("course_type")

        if name and code and course_type:

            Department.objects.create(
                name=name,
                code=code,
                course_type=course_type
            )

            return redirect("departments")

    return render(
        request,
        "evaluation/add_department.html"
    )
# =========================================================
# EDIT DEPARTMENT
# =========================================================

def edit_department(request, department_id):

    department = get_object_or_404(
        Department,
        id=department_id
    )

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        code = request.POST.get("code", "").strip()
        course_type = request.POST.get("course_type", "").strip()

        # -----------------------------
        # VALIDATION
        # -----------------------------

        if not name:

            return render(
                request,
                "evaluation/edit_department.html",
                {
                    "department": department,
                    "error": "Department name is required."
                }
            )

        if not code:

            return render(
                request,
                "evaluation/edit_department.html",
                {
                    "department": department,
                    "error": "Department code is required."
                }
            )

        if course_type not in ["UG", "PG"]:

            return render(
                request,
                "evaluation/edit_department.html",
                {
                    "department": department,
                    "error": "Please select UG or PG."
                }
            )

        # -----------------------------
        # DUPLICATE CODE CHECK
        # -----------------------------

        if Department.objects.filter(
            code=code
        ).exclude(
            id=department.id
        ).exists():

            return render(
                request,
                "evaluation/edit_department.html",
                {
                    "department": department,
                    "error": "Department code already exists."
                }
            )

        # -----------------------------
        # UPDATE DEPARTMENT
        # -----------------------------

        department.name = name
        department.code = code
        department.course_type = course_type

        department.save()

        # -----------------------------
        # REDIRECT
        # -----------------------------

        return redirect("departments")

    # -----------------------------
    # GET REQUEST
    # -----------------------------

    return render(
        request,
        "evaluation/edit_department.html",
        {
            "department": department
        }
    )
# =========================================================
# DELETE DEPARTMENT
# =========================================================

@admin_required
@require_POST
def delete_department(request, department_id):

    department = get_object_or_404(
        Department,
        id=department_id
    )

    department.delete()

    messages.success(
        request,
        "Department deleted successfully."
    )

    return redirect("departments")


# =========================================================
# SUBJECTS
# =========================================================

@admin_required
def subjects(request):

    subject_list = (
        Subject.objects
        .select_related("department")
        .order_by(
            "course_type",
            "semester",
            "name"
        )
    )

    return render(
        request,
        "evaluation/subjects.html",
        {
            "subjects": subject_list
        }
    )


# =========================================================
# ADD SUBJECT
# =========================================================



@login_required
def add_subject(request):

    if not request.user.is_superuser:
        return redirect("admin_login")

    departments = Department.objects.all().order_by("name")

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        code = request.POST.get("code", "").strip()
        department_id = request.POST.get("department")
        course_type = request.POST.get("course_type", "UG")
        semester = request.POST.get("semester")
        max_marks = request.POST.get("max_marks", "100")

        if not name or not code or not department_id or not semester:
            return render(
                request,
                "evaluation/add_subject.html",
                {
                    "departments": departments,
                    "error": "Please fill all required fields."
                }
            )

        if Subject.objects.filter(code=code).exists():
            return render(
                request,
                "evaluation/add_subject.html",
                {
                    "departments": departments,
                    "error": "Subject code already exists."
                }
            )

        department = get_object_or_404(
            Department,
            id=department_id
        )

        Subject.objects.create(
            name=name,
            code=code,
            department=department,
            course_type=course_type,
            semester=int(semester),
            max_marks=int(max_marks)
        )

        messages.success(
            request,
            f"{course_type} subject added successfully."
        )

        return redirect("subjects")

    return render(
        request,
        "evaluation/add_subject.html",
        {
            "departments": departments
        }
    )
# =========================================================
# EDIT SUBJECT
# =========================================================

@admin_required
def edit_subject(request, subject_id):

    subject = get_object_or_404(
        Subject,
        id=subject_id
    )

    departments_list = Department.objects.all().order_by("name")

    if request.method == "POST":

        name = request.POST.get(
            "name",
            ""
        ).strip()

        code = request.POST.get(
            "code",
            ""
        ).strip().upper()

        department_id = request.POST.get(
            "department"
        )

        course_type = request.POST.get(
            "course_type",
            "UG"
        ).upper()

        semester = request.POST.get(
            "semester"
        )

        max_marks = request.POST.get(
            "max_marks",
            "100"
        )

        if not name or not code:

            messages.error(
                request,
                "Subject name and code are required."
            )

            return redirect(
                "edit_subject",
                subject_id=subject.id
            )

        if Subject.objects.filter(
            code=code
        ).exclude(
            id=subject.id
        ).exists():

            messages.error(
                request,
                "Subject code already exists."
            )

            return redirect(
                "edit_subject",
                subject_id=subject.id
            )

        try:

            semester = int(semester)

            max_marks = Decimal(max_marks)

        except (ValueError, TypeError):

            messages.error(
                request,
                "Semester and maximum marks must be valid."
            )

            return redirect(
                "edit_subject",
                subject_id=subject.id
            )

        department = None

        if department_id:

            department = get_object_or_404(
                Department,
                id=department_id
            )

        subject.name = name
        subject.code = code
        subject.department = department
        subject.course_type = course_type
        subject.semester = semester
        subject.max_marks = max_marks

        try:

            subject.full_clean()

            subject.save()

        except Exception as e:

            messages.error(
                request,
                f"Subject could not be updated: {e}"
            )

            return redirect(
                "edit_subject",
                subject_id=subject.id
            )

        messages.success(
            request,
            "Subject updated successfully."
        )

        return redirect("subjects")

    return render(
        request,
        "evaluation/edit_subject.html",
        {
            "subject": subject,
            "departments": departments_list
        }
    )


# =========================================================
# DELETE SUBJECT
# =========================================================

@admin_required
@require_POST
def delete_subject(request, subject_id):

    subject = get_object_or_404(
        Subject,
        id=subject_id
    )

    subject.delete()

    messages.success(
        request,
        "Subject deleted successfully."
    )

    return redirect("subjects")


# =========================================================
# TEACHERS
# =========================================================

@admin_required
def teachers(request):

    teacher_list = (
        Teacher.objects
        .select_related(
            "user",
            "department"
        )
        .prefetch_related("subjects")
        .order_by("name")
    )

    return render(
        request,
        "evaluation/teachers.html",
        {
            "teachers": teacher_list
        }
    )


# =========================================================
# ADD TEACHER
# =========================================================

@admin_required
def add_teacher(request):

    departments_list = Department.objects.all().order_by("name")

    if request.method == "POST":

        name = request.POST.get(
            "name",
            ""
        ).strip()

        employee_id = request.POST.get(
            "employee_id",
            ""
        ).strip().upper()

        email = request.POST.get(
            "email",
            ""
        ).strip()

        username = request.POST.get(
            "username",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )

        department_id = request.POST.get(
            "department"
        )

        if not name or not employee_id or not username or not password:

            messages.error(
                request,
                "Name, Employee ID, Username and Password are required."
            )

            return render(
                request,
                "evaluation/add_teacher.html",
                {
                    "departments": departments_list
                }
            )

        if Teacher.objects.filter(
            employee_id=employee_id
        ).exists():

            messages.error(
                request,
                "Employee ID already exists."
            )

            return render(
                request,
                "evaluation/add_teacher.html",
                {
                    "departments": departments_list
                }
            )

        if User.objects.filter(
            username=username
        ).exists():

            messages.error(
                request,
                "Username already exists."
            )

            return render(
                request,
                "evaluation/add_teacher.html",
                {
                    "departments": departments_list
                }
            )

        department = None

        if department_id:

            department = get_object_or_404(
                Department,
                id=department_id
            )

        try:

            with transaction.atomic():

                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )

                teacher = Teacher.objects.create(
                    user=user,
                    name=name,
                    employee_id=employee_id,
                    email=email,
                    department=department,
                    is_active=True
                )

        except Exception as e:

            messages.error(
                request,
                f"Teacher could not be added: {e}"
            )

            return render(
                request,
                "evaluation/add_teacher.html",
                {
                    "departments": departments_list
                }
            )

        messages.success(
            request,
            f"Teacher {teacher.name} created successfully."
        )

        return redirect("teachers")

    return render(
        request,
        "evaluation/add_teacher.html",
        {
            "departments": departments_list
        }
    )


# =========================================================
# EDIT TEACHER
# =========================================================

@admin_required
def edit_teacher(request, teacher_id):

    teacher = get_object_or_404(
        Teacher.objects.select_related("user"),
        id=teacher_id
    )

    departments_list = Department.objects.all().order_by("name")

    if request.method == "POST":

        name = request.POST.get(
            "name",
            ""
        ).strip()

        employee_id = request.POST.get(
            "employee_id",
            ""
        ).strip().upper()

        email = request.POST.get(
            "email",
            ""
        ).strip()

        department_id = request.POST.get(
            "department"
        )

        is_active = request.POST.get(
            "is_active"
        ) == "on"

        if not name or not employee_id:

            messages.error(
                request,
                "Name and Employee ID are required."
            )

            return redirect(
                "edit_teacher",
                teacher_id=teacher.id
            )

        if Teacher.objects.filter(
            employee_id=employee_id
        ).exclude(
            id=teacher.id
        ).exists():

            messages.error(
                request,
                "Employee ID already exists."
            )

            return redirect(
                "edit_teacher",
                teacher_id=teacher.id
            )

        department = None

        if department_id:

            department = get_object_or_404(
                Department,
                id=department_id
            )

        teacher.name = name
        teacher.employee_id = employee_id
        teacher.email = email
        teacher.department = department
        teacher.is_active = is_active

        teacher.save()

        if teacher.user:

            teacher.user.email = email
            teacher.user.save()

        messages.success(
            request,
            "Teacher updated successfully."
        )

        return redirect("teachers")

    return render(
        request,
        "evaluation/edit_teacher.html",
        {
            "teacher": teacher,
            "departments": departments_list
        }
    )


# =========================================================
# DELETE TEACHER
# =========================================================

@admin_required
@require_POST
def delete_teacher(request, teacher_id):

    teacher = get_object_or_404(
        Teacher,
        id=teacher_id
    )

    user = teacher.user

    teacher.delete()

    if user:

        user.delete()

    messages.success(
        request,
        "Teacher deleted successfully."
    )

    return redirect("teachers")


# =========================================================
# SUBJECT REQUESTS
# =========================================================

@admin_required
def subject_requests(request):

    request_list = (
        TeacherSubjectRequest.objects
        .select_related(
            "teacher",
            "teacher__user",
            "teacher__department",
            "subject",
            "subject__department",
        )
        .order_by("-applied_at")
    )

    return render(
        request,
        "evaluation/subject_requests.html",
        {
            "requests": request_list
        }
    )


# =========================================================
# APPROVE SUBJECT REQUEST
# =========================================================

@admin_required
@require_POST
def approve_subject_request(request, request_id):

    subject_request = get_object_or_404(
        TeacherSubjectRequest.objects.select_related(
            "teacher",
            "subject"
        ),
        id=request_id
    )

    if subject_request.status == "APPROVED":

        messages.info(
            request,
            "This subject request is already approved."
        )

        return redirect("subject_requests")

    if subject_request.status != "PENDING":

        messages.warning(
            request,
            "Only pending requests can be approved."
        )

        return redirect("subject_requests")

    try:

        with transaction.atomic():

            subject_request.status = "APPROVED"

            subject_request.approved_at = timezone.now()

            subject_request.rejected_at = None

            subject_request.admin_remark = "Approved by Admin"

            subject_request.save()

            # IMPORTANT:
            # Approved subject is added to teacher's subjects

            subject_request.teacher.subjects.add(
                subject_request.subject
            )

        messages.success(
            request,
            f"{subject_request.teacher.name} approved for "
            f"{subject_request.subject.name}."
        )

    except Exception as e:

        messages.error(
            request,
            f"Request could not be approved: {e}"
        )

    return redirect("subject_requests")


# =========================================================
# REJECT SUBJECT REQUEST
# =========================================================

@admin_required
@require_POST
def reject_subject_request(request, request_id):

    subject_request = get_object_or_404(
        TeacherSubjectRequest.objects.select_related(
            "teacher",
            "subject"
        ),
        id=request_id
    )

    if subject_request.status != "PENDING":

        messages.warning(
            request,
            "Only pending requests can be rejected."
        )

        return redirect("subject_requests")

    subject_request.status = "REJECTED"

    subject_request.rejected_at = timezone.now()

    subject_request.approved_at = None

    subject_request.admin_remark = "Rejected by Admin"

    subject_request.save()

    messages.success(
        request,
        f"Subject request of {subject_request.teacher.name} "
        f"has been rejected."
    )

    return redirect("subject_requests")


# =========================================================
# PAPERS
# =========================================================




# =========================================================
# ALLOCATIONS
# =========================================================

@admin_required
def allocations(request):

    allocation_list = (
        PaperAllocation.objects
        .select_related(
            "paper",
            "paper__subject",
            "paper__subject__department",
            "teacher",
            "teacher__department"
        )
        .order_by("-allocated_at")
    )

    # Papers available for automatic allocation
    paper_list = (
        Paper.objects
        .select_related(
            "subject",
            "subject__department"
        )
        .order_by("-exam_date")
    )

    return render(
        request,
        "evaluation/allocations.html",
        {
            "allocations": allocation_list,
            "papers": paper_list
        }
    )


# =========================================================
# ADD ALLOCATION
# =========================================================

# =========================================================
# ADD ALLOCATION
# =========================================================

@admin_required
def add_allocation(request):

    papers_list = (
        Paper.objects
        .select_related(
            "subject"
        )
        .order_by("-exam_date")
    )

    teachers_list = (
        Teacher.objects
        .filter(is_active=True)
        .prefetch_related("subjects")
        .order_by("name")
    )

    if request.method == "POST":

        paper_id = request.POST.get(
            "paper"
        )

        teacher_id = request.POST.get(
            "teacher"
        )

        assigned_papers = request.POST.get(
            "assigned_papers"
        )

        start_date = request.POST.get(
            "start_date"
        )

        deadline = request.POST.get(
            "deadline"
        )

        try:

            paper = get_object_or_404(
                Paper,
                id=paper_id
            )

            teacher = get_object_or_404(
                Teacher,
                id=teacher_id,
                is_active=True
            )

            assigned_papers = int(
                assigned_papers
            )

        except (ValueError, TypeError):

            messages.error(
                request,
                "Invalid allocation details."
            )

            return render(
                request,
                "evaluation/add_allocation.html",
                {
                    "papers": papers_list,
                    "teachers": teachers_list
                }
            )

        if assigned_papers <= 0:

            messages.error(
                request,
                "Assigned papers must be greater than zero."
            )

            return render(
                request,
                "evaluation/add_allocation.html",
                {
                    "papers": papers_list,
                    "teachers": teachers_list
                }
            )

        # Teacher must have approved subject

        if not teacher.subjects.filter(
            id=paper.subject_id
        ).exists():

            messages.error(
                request,
                "This teacher is not approved for this subject."
            )

            return render(
                request,
                "evaluation/add_allocation.html",
                {
                    "papers": papers_list,
                    "teachers": teachers_list
                }
            )

        if assigned_papers > paper.total_papers:

            messages.error(
                request,
                "Assigned papers cannot exceed total papers."
            )

            return render(
                request,
                "evaluation/add_allocation.html",
                {
                    "papers": papers_list,
                    "teachers": teachers_list
                }
            )

        allocation = PaperAllocation(
            paper=paper,
            teacher=teacher,
            assigned_papers=assigned_papers,
            checked_papers=0,
            start_date=start_date,
            deadline=deadline,
            status="ALLOCATED"
        )

        try:

            allocation.full_clean()

            allocation.save()

        except Exception as e:

            messages.error(
                request,
                f"Allocation could not be created: {e}"
            )

            return render(
                request,
                "evaluation/add_allocation.html",
                {
                    "papers": papers_list,
                    "teachers": teachers_list
                }
            )

        messages.success(
            request,
            f"{assigned_papers} papers allocated to "
            f"{teacher.name}."
        )

        return redirect("allocations")

    return render(
        request,
        "evaluation/add_allocation.html",
        {
            "papers": papers_list,
            "teachers": teachers_list
        }
    )



# =========================================================
# AUTOMATIC PAPER ALLOCATION
# =========================================================

@admin_required
@require_POST
def auto_allocate(request):

    paper_id = request.POST.get("paper")
    deadline = request.POST.get("deadline")

    paper = get_object_or_404(
        Paper.objects.select_related(
            "subject",
            "subject__department"
        ),
        id=paper_id
    )

    if not deadline:
        messages.error(request, "Please select allocation deadline.")
        return redirect("allocations")

    try:
        from datetime import date
        deadline_date = date.fromisoformat(deadline)
    except ValueError:
        messages.error(request, "Invalid deadline date.")
        return redirect("allocations")

    start_date = timezone.localdate()

    if deadline_date < start_date:
        messages.error(request, "Deadline cannot be in the past.")
        return redirect("allocations")

    # Already allocated papers
    already_allocated = (
        PaperAllocation.objects
        .filter(paper=paper)
        .aggregate(total=Sum("assigned_papers"))["total"] or 0
    )

    remaining = paper.total_papers - already_allocated

    if remaining <= 0:
        messages.warning(request, "All papers are already allocated.")
        return redirect("allocations")

    # Only active teachers with approved subject
    teachers = list(
        Teacher.objects.filter(
            is_active=True,
            department=paper.subject.department,
            subjects=paper.subject
        ).distinct().order_by("name")
    )

    if not teachers:
        messages.error(
            request,
            "No eligible active teachers found for this subject."
        )
        return redirect("allocations")

    # Calculate each teacher's current pending workload
    workload = {}

    for teacher in teachers:
        allocations = PaperAllocation.objects.filter(
            teacher=teacher
        )

        workload[teacher.id] = sum(
            max(0, a.assigned_papers - a.checked_papers)
            for a in allocations
        )

    distribution = {teacher.id: 0 for teacher in teachers}

    # Give papers one by one to the teacher with least workload
    for _ in range(remaining):
        teacher = min(
            teachers,
            key=lambda t: (workload[t.id], t.name)
        )

        distribution[teacher.id] += 1
        workload[teacher.id] += 1

    try:
        with transaction.atomic():

            for teacher in teachers:
                count = distribution[teacher.id]

                if count <= 0:
                    continue

                allocation = PaperAllocation(
                    paper=paper,
                    teacher=teacher,
                    assigned_papers=count,
                    checked_papers=0,
                    start_date=start_date,
                    deadline=deadline_date,
                    status="ALLOCATED"
                )

                allocation.full_clean()
                allocation.save()

        messages.success(
            request,
            f"{remaining} papers automatically allocated among "
            f"{len(teachers)} eligible teachers."
        )

    except Exception as e:
        messages.error(
            request,
            f"Automatic allocation failed: {e}"
        )

    return redirect("allocations")








# =========================================================
# EDIT ALLOCATION
# =========================================================

@admin_required
def edit_allocation(request, allocation_id):

    allocation = get_object_or_404(
        PaperAllocation,
        id=allocation_id
    )

    papers_list = Paper.objects.all().order_by(
        "-exam_date"
    )

    teachers_list = (
        Teacher.objects
        .filter(is_active=True)
        .prefetch_related("subjects")
        .order_by("name")
    )

    if request.method == "POST":

        paper_id = request.POST.get(
            "paper"
        )

        teacher_id = request.POST.get(
            "teacher"
        )

        assigned_papers = request.POST.get(
            "assigned_papers"
        )

        start_date = request.POST.get(
            "start_date"
        )

        deadline = request.POST.get(
            "deadline"
        )

        try:

            paper = get_object_or_404(
                Paper,
                id=paper_id
            )

            teacher = get_object_or_404(
                Teacher,
                id=teacher_id,
                is_active=True
            )

            assigned_papers = int(
                assigned_papers
            )

        except (ValueError, TypeError):

            messages.error(
                request,
                "Invalid allocation details."
            )

            return redirect(
                "edit_allocation",
                allocation_id=allocation.id
            )

        if assigned_papers < allocation.checked_papers:

            messages.error(
                request,
                "Assigned papers cannot be less than checked papers."
            )

            return redirect(
                "edit_allocation",
                allocation_id=allocation.id
            )

        if not teacher.subjects.filter(
            id=paper.subject_id
        ).exists():

            messages.error(
                request,
                "Teacher is not approved for this subject."
            )

            return redirect(
                "edit_allocation",
                allocation_id=allocation.id
            )

        allocation.paper = paper

        allocation.teacher = teacher

        allocation.assigned_papers = assigned_papers

        allocation.start_date = start_date

        allocation.deadline = deadline

        try:

            allocation.full_clean()

            allocation.save()

        except Exception as e:

            messages.error(
                request,
                f"Allocation could not be updated: {e}"
            )

            return redirect(
                "edit_allocation",
                allocation_id=allocation.id
            )

        messages.success(
            request,
            "Allocation updated successfully."
        )

        return redirect("allocations")

    return render(
        request,
        "evaluation/edit_allocation.html",
        {
            "allocation": allocation,
            "papers": papers_list,
            "teachers": teachers_list
        }
    )


# =========================================================
# DELETE ALLOCATION
# =========================================================

@admin_required
@require_POST
def delete_allocation(request, allocation_id):

    allocation = get_object_or_404(
        PaperAllocation,
        id=allocation_id
    )

    allocation.delete()

    messages.success(
        request,
        "Allocation deleted successfully."
    )

    return redirect("allocations")


# =========================================================
# ADMIN UPDATE CHECKED PAPERS
# =========================================================

@admin_required
@require_POST
def update_checked_papers(
    request,
    allocation_id
):

    allocation = get_object_or_404(
        PaperAllocation,
        id=allocation_id
    )

    checked_papers = request.POST.get(
        "checked_papers"
    )

    try:

        checked_papers = int(
            checked_papers
        )

    except (ValueError, TypeError):

        messages.error(
            request,
            "Checked papers must be a valid number."
        )

        return redirect("allocations")

    if checked_papers < 0:

        messages.error(
            request,
            "Checked papers cannot be negative."
        )

        return redirect("allocations")

    if checked_papers > allocation.assigned_papers:

        messages.error(
            request,
            "Checked papers cannot exceed assigned papers."
        )

        return redirect("allocations")

    allocation.checked_papers = checked_papers

    if checked_papers == 0:

        allocation.status = "ALLOCATED"

    elif checked_papers < allocation.assigned_papers:

        allocation.status = "IN_PROGRESS"

    else:

        allocation.status = "SUBMITTED"

        allocation.submitted_at = timezone.now()

    allocation.save()

    messages.success(
        request,
        "Checked paper count updated."
    )

    return redirect("allocations")


# =========================================================
# VERIFICATION
# =========================================================

@admin_required
def verification(request):

    verification_list = (
        PaperAllocation.objects
        .filter(
            status__in=[
                "SUBMITTED",
                "VERIFICATION",
                "APPROVED",
                "REJECTED"
            ]
        )
        .select_related(
            "paper",
            "paper__subject",
            "teacher"
        )
        .order_by("-submitted_at")
    )

    return render(
        request,
        "evaluation/verification.html",
        {
            "allocations": verification_list
        }
    )


# =========================================================
# APPROVE CHECKING
# =========================================================

@admin_required
@require_POST
def approve_checking(
    request,
    allocation_id
):

    allocation = get_object_or_404(
        PaperAllocation,
        id=allocation_id
    )

    if allocation.checked_papers != allocation.assigned_papers:

        messages.error(
            request,
            "All assigned papers must be checked before approval."
        )

        return redirect("verification")

    try:

        with transaction.atomic():

            allocation.status = "APPROVED"

            allocation.verified_at = timezone.now()

            allocation.save()

            checking_record, created = (
                CheckingRecord.objects.get_or_create(
                    allocation=allocation
                )
            )

            checking_record.checked_papers = (
                allocation.checked_papers
            )

            checking_record.submitted = True

            checking_record.submitted_at = (
                checking_record.submitted_at
                or timezone.now()
            )

            checking_record.admin_verified = True

            checking_record.verification_remark = (
                "Checking approved by Admin."
            )

            checking_record.updated_at = timezone.now()

            checking_record.save()

            # Create allowance automatically

            allowance, created = Allowance.objects.get_or_create(
                allocation=allocation,
                defaults={
                    "teacher": allocation.teacher,
                    "checked_papers": allocation.checked_papers,
                    "rate_per_paper": Decimal("6.00"),
                    "status": "PENDING"
                }
            )

            if not created:

                allowance.teacher = allocation.teacher

                allowance.checked_papers = (
                    allocation.checked_papers
                )

                allowance.rate_per_paper = Decimal("6.00")

                allowance.save()

        messages.success(
            request,
            "Checking approved and allowance generated at ₹6 per paper."
        )

    except Exception as e:

        messages.error(
            request,
            f"Checking approval failed: {e}"
        )

    return redirect("verification")


# =========================================================
# REJECT CHECKING
# =========================================================

@admin_required
@require_POST
def reject_checking(
    request,
    allocation_id
):

    allocation = get_object_or_404(
        PaperAllocation,
        id=allocation_id
    )

    remark = request.POST.get(
        "remark",
        ""
    ).strip()

    allocation.status = "REJECTED"

    allocation.admin_remark = (
        remark or "Checking rejected by Admin."
    )

    allocation.save()

    checking_record, created = (
        CheckingRecord.objects.get_or_create(
            allocation=allocation
        )
    )

    checking_record.admin_verified = False

    checking_record.verification_remark = (
        remark or "Checking rejected by Admin."
    )

    checking_record.updated_at = timezone.now()

    checking_record.save()

    messages.success(
        request,
        "Checking rejected."
    )

    return redirect("verification")


# =========================================================
# ALLOWANCES
# =========================================================

@admin_required
def allowances(request):

    allowance_list = (
        Allowance.objects
        .select_related(
            "teacher",
            "allocation",
            "allocation__paper",
            "allocation__paper__subject"
        )
        .order_by("-created_at")
    )

    total_pending = (
        Allowance.objects
        .filter(status="PENDING")
        .aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    total_approved = (
        Allowance.objects
        .filter(status="APPROVED")
        .aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    total_paid = (
        Allowance.objects
        .filter(status="PAID")
        .aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    return render(
        request,
        "evaluation/allowances.html",
        {
            "allowances": allowance_list,
            "total_pending": total_pending,
            "total_approved": total_approved,
            "total_paid": total_paid
        }
    )


# =========================================================
# CREATE ALLOWANCE
# =========================================================

@admin_required
@require_POST
def create_allowance(
    request,
    allocation_id
):

    allocation = get_object_or_404(
        PaperAllocation,
        id=allocation_id
    )

    if allocation.checked_papers <= 0:

        messages.error(
            request,
            "Allowance cannot be created before papers are checked."
        )

        return redirect("allowances")

    allowance, created = Allowance.objects.get_or_create(
        allocation=allocation,
        defaults={
            "teacher": allocation.teacher,
            "checked_papers": allocation.checked_papers,
            "rate_per_paper": Decimal("6.00"),
            "status": "PENDING"
        }
    )

    if not created:

        allowance.checked_papers = (
            allocation.checked_papers
        )

        allowance.rate_per_paper = Decimal("6.00")

        allowance.save()

    messages.success(
        request,
        f"Allowance created: ₹{allowance.amount}"
    )

    return redirect("allowances")


# =========================================================
# APPROVE ALLOWANCE
# =========================================================

@admin_required
@require_POST
def approve_allowance(
    request,
    allowance_id
):

    allowance = get_object_or_404(
        Allowance,
        id=allowance_id
    )

    if allowance.status != "PENDING":

        messages.warning(
            request,
            "Only pending allowances can be approved."
        )

        return redirect("allowances")

    allowance.status = "APPROVED"

    allowance.approved_at = timezone.now()

    allowance.admin_remark = (
        "Allowance approved by Admin."
    )

    allowance.save()

    messages.success(
        request,
        f"Allowance ₹{allowance.amount} approved."
    )

    return redirect("allowances")


# =========================================================
# PAY ALLOWANCE
# =========================================================

@admin_required
@require_POST
def pay_allowance(
    request,
    allowance_id
):

    allowance = get_object_or_404(
        Allowance,
        id=allowance_id
    )

    if allowance.status != "APPROVED":

        messages.warning(
            request,
            "Only approved allowances can be paid."
        )

        return redirect("allowances")

    payment_reference = request.POST.get(
        "payment_reference",
        ""
    ).strip()

    payment_method = request.POST.get(
        "payment_method",
        "BANK"
    ).strip()

    with transaction.atomic():

        payment = Payment.objects.create(
            teacher=allowance.teacher,
            allowance=allowance,
            amount=allowance.amount,
            payment_date=timezone.now().date(),
            status="PAID",
            payment_reference=payment_reference,
            payment_method=payment_method,
            remarks="Allowance paid by Admin."
        )

        allowance.status = "PAID"

        allowance.paid_at = timezone.now()

        allowance.save()

        allocation = allowance.allocation

        allocation.status = "COMPLETED"

        allocation.save()

    messages.success(
        request,
        f"Payment of ₹{payment.amount} completed."
    )

    return redirect("allowances")


# =========================================================
# PAYMENTS
# =========================================================

@admin_required
def payments(request):

    # =========================================================
    # AUTO CREATE PAYMENT RECORD FOR APPROVED ALLOWANCES
    # =========================================================

    approved_allowances = Allowance.objects.filter(
        status="APPROVED"
    ).select_related(
        "teacher",
        "allocation",
        "allocation__paper",
        "allocation__paper__subject"
    )

    for allowance in approved_allowances:

        # Payment already exists?
        payment_exists = Payment.objects.filter(
            allowance=allowance
        ).exists()

        # If not, create payment automatically
        if not payment_exists:

            Payment.objects.create(
                teacher=allowance.teacher,
                allowance=allowance,
                amount=allowance.amount,
                payment_date=timezone.now().date(),
                status="PAID",
                payment_reference=f"PC-{allowance.id:06d}",
                payment_method="PaperCheck",
                remarks="Allowance receipt generated automatically."
            )

    # =========================================================
    # PAYMENT HISTORY
    # =========================================================

    payment_list = (
        Payment.objects
        .select_related(
            "teacher",
            "allowance",
            "allowance__allocation",
            "allowance__allocation__paper",
            "allowance__allocation__paper__subject"
        )
        .order_by("-created_at")
    )

    # =========================================================
    # TOTAL PAID
    # =========================================================

    total_paid = (
        Payment.objects
        .filter(status="PAID")
        .aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    # =========================================================
    # TOTAL PENDING
    # =========================================================

    total_pending = (
        Payment.objects
        .filter(status="PENDING")
        .aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    # =========================================================
    # PAGE
    # =========================================================

    return render(
        request,
        "evaluation/payments.html",
        {
            "payments": payment_list,
            "total_paid": total_paid,
            "total_pending": total_pending
        }
    )

@login_required
def bulk_import(request):

    if not request.user.is_superuser:
        return redirect("admin_login")

    if request.method == "POST":

        uploaded_file = request.FILES.get("file")

        if not uploaded_file:
            return render(
                request,
                "evaluation/bulk_import.html",
                {
                    "error": "Please select an Excel file."
                }
            )

        if not uploaded_file.name.lower().endswith(
            (".xlsx", ".xls")
        ):
            return render(
                request,
                "evaluation/bulk_import.html",
                {
                    "error": "Only Excel files are allowed."
                }
            )

        try:

            excel_file = pd.ExcelFile(uploaded_file)

            sheet_names = excel_file.sheet_names

            messages.success(
                request,
                "Excel file uploaded successfully."
            )

            return redirect("bulk_import")

        except Exception as e:

            return render(
                request,
                "evaluation/bulk_import.html",
                {
                    "error": f"Import failed: {str(e)}"
                }
            )

    return render(
        request,
        "evaluation/bulk_import.html"
    )


# =========================================================
# IMPORT DEPARTMENTS FROM EXCEL
# =========================================================

@admin_required
def import_departments(request):

    if request.method == "POST":

        uploaded_file = request.FILES.get("file")

        # File check
        if not uploaded_file:
            messages.error(
                request,
                "Please select a Department Excel file."
            )
            return redirect("import_departments")

        # Excel extension check
        if not uploaded_file.name.lower().endswith((".xlsx", ".xls")):
            messages.error(
                request,
                "Only Excel files (.xlsx / .xls) are allowed."
            )
            return redirect("import_departments")

        try:

            # Read Excel
            df = pd.read_excel(uploaded_file)

            # Remove empty rows
            df = df.dropna(how="all")

            # Clean column names
            df.columns = [
                str(column).strip().lower()
                for column in df.columns
            ]

            # Required columns
            required_columns = ["name", "code"]

            missing_columns = [
                column
                for column in required_columns
                if column not in df.columns
            ]

            if missing_columns:

                messages.error(
                    request,
                    "Missing columns: "
                    + ", ".join(missing_columns)
                    + ". Required columns are: name, code"
                )

                return redirect("import_departments")

            imported_count = 0
            skipped_count = 0

            # Process each row
            for _, row in df.iterrows():

                name = str(row["name"]).strip()
                code = str(row["code"]).strip().upper()

                # Ignore blank rows
                if not name or not code:
                    skipped_count += 1
                    continue

                # Check duplicate code
                if Department.objects.filter(code=code).exists():
                    skipped_count += 1
                    continue

                # Create Department
                Department.objects.create(
                    name=name,
                    code=code
                )

                imported_count += 1

            # Success message
            messages.success(
                request,
                f"{imported_count} department(s) imported successfully."
            )

            if skipped_count > 0:

                messages.warning(
                    request,
                    f"{skipped_count} row(s) skipped because they were "
                    f"blank or already existed."
                )

            return redirect("departments")

        except Exception as e:

            messages.error(
                request,
                f"Department import failed: {str(e)}"
            )

            return redirect("import_departments")

    return render(
        request,
        "evaluation/import_departments.html"
    )

# =========================================================
# IMPORT TEACHERS FROM EXCEL
# =========================================================
# =========================================================
# IMPORT TEACHERS FROM EXCEL
# =========================================================

@login_required
def import_teachers(request):

    if not request.user.is_superuser:
        return redirect("admin_login")

    if request.method == "POST":

        uploaded_file = request.FILES.get("file")

        if not uploaded_file:
            messages.error(request, "Please select an Excel file.")
            return redirect("import_teachers")

        if not uploaded_file.name.lower().endswith((".xlsx", ".xls")):
            messages.error(
                request,
                "Only Excel files (.xlsx or .xls) are allowed."
            )
            return redirect("import_teachers")

        try:

            df = pd.read_excel(uploaded_file)

            # Remove completely empty rows
            df = df.dropna(how="all")

            # Required columns
            required_columns = [
                "name",
                "employee_id",
                "email",
                "department"
            ]

            missing_columns = [
                column
                for column in required_columns
                if column not in df.columns
            ]

            if missing_columns:

                messages.error(
                    request,
                    "Missing columns: "
                    + ", ".join(missing_columns)
                )

                return redirect("import_teachers")

            added = 0
            skipped = 0

            for _, row in df.iterrows():

                name = str(row["name"]).strip()
                employee_id = str(row["employee_id"]).strip()
                email = str(row["email"]).strip()

                department_name = str(
                    row["department"]
                ).strip()

                # Skip blank teacher
                if not name or not employee_id:
                    skipped += 1
                    continue

                # Check duplicate employee ID
                if Teacher.objects.filter(
                    employee_id=employee_id
                ).exists():

                    skipped += 1
                    continue

                # Department
                department = None

                if department_name and department_name.lower() != "nan":

                    department = Department.objects.filter(
                        name__iexact=department_name
                    ).first()

                # Create teacher
                Teacher.objects.create(
                    name=name,
                    employee_id=employee_id,
                    email=email if email.lower() != "nan" else "",
                    department=department,
                    is_active=True
                )

                added += 1

            messages.success(
                request,
                f"{added} teacher(s) imported successfully. "
                f"{skipped} record(s) skipped."
            )

            return redirect("teachers")

        except Exception as e:

            messages.error(
                request,
                f"Import failed: {str(e)}"
            )

            return redirect("import_teachers")

    return render(
        request,
        "evaluation/import_teachers.html"
    )


@login_required
def import_subjects(request):

    if not request.user.is_superuser:
        return redirect("admin_login")

    if request.method == "POST":

        uploaded_file = request.FILES.get("file")

        if not uploaded_file:
            messages.error(
                request,
                "Please select an Excel file."
            )
            return redirect("import_subjects")

        if not uploaded_file.name.lower().endswith(
            (".xlsx", ".xls")
        ):
            messages.error(
                request,
                "Only Excel files (.xlsx or .xls) are allowed."
            )
            return redirect("import_subjects")

        try:

            df = pd.read_excel(uploaded_file)

            # Remove completely empty rows
            df = df.dropna(how="all")

            required_columns = [
                "name",
                "code",
                "course_type",
                "department",
                "semester",
                "max_marks"
            ]

            missing_columns = [
                column
                for column in required_columns
                if column not in df.columns
            ]

            if missing_columns:

                messages.error(
                    request,
                    "Missing columns: "
                    + ", ".join(missing_columns)
                )

                return redirect("import_subjects")

            added = 0
            skipped = 0

            for _, row in df.iterrows():

                name = str(row["name"]).strip()
                code = str(row["code"]).strip()
                course_type = str(
                    row["course_type"]
                ).strip().upper()

                department_name = str(
                    row["department"]
                ).strip()

                try:
                    semester = int(
                        float(row["semester"])
                    )
                except:
                    skipped += 1
                    continue

                try:
                    max_marks = int(
                        float(row["max_marks"])
                    )
                except:
                    max_marks = 100

                # ---------------------------------
                # REQUIRED DATA CHECK
                # ---------------------------------

                if (
                    not name
                    or not code
                    or not department_name
                ):
                    skipped += 1
                    continue

                # ---------------------------------
                # COURSE TYPE CHECK
                # ---------------------------------

                if course_type not in ["UG", "PG"]:
                    skipped += 1
                    continue

                # ---------------------------------
                # SEMESTER CHECK
                # ---------------------------------

                if course_type == "UG":

                    if semester < 1 or semester > 6:
                        skipped += 1
                        continue

                elif course_type == "PG":

                    if semester < 1 or semester > 4:
                        skipped += 1
                        continue

                # ---------------------------------
                # DUPLICATE CODE
                # ---------------------------------

                if Subject.objects.filter(
                    code=code
                ).exists():

                    skipped += 1
                    continue

                # ---------------------------------
                # FIND DEPARTMENT
                # ---------------------------------

                department = Department.objects.filter(
                    name__iexact=department_name
                ).first()

                if not department:

                    skipped += 1
                    continue

                # ---------------------------------
                # CREATE SUBJECT
                # ---------------------------------

                Subject.objects.create(
                    name=name,
                    code=code,
                    department=department,
                    course_type=course_type,
                    semester=semester,
                    max_marks=max_marks
                )

                added += 1

            messages.success(
                request,
                f"{added} subject(s) imported successfully. "
                f"{skipped} record(s) skipped."
            )

            return redirect("subjects")

        except Exception as e:

            messages.error(
                request,
                f"Import failed: {str(e)}"
            )

            return redirect("import_subjects")

    return render(
        request,
        "evaluation/import_subjects.html"
    )


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404

from .models import Department, Subject


@login_required
def department_details(request, department_id):
    department = get_object_or_404(
        Department,
        id=department_id
    )

    semesters = []

    for semester in range(1, 7):
        subjects = Subject.objects.filter(
            department=department,
            semester=semester
        ).order_by('code')

        semesters.append({
            'number': semester,
            'subjects': subjects,
            'count': subjects.count(),
        })

    return render(
        request,
        'evaluation/department_details.html',
        {
            'department': department,
            'semesters': semesters,
        }
    )






def update_checked_papers(request, allocation_id):
    allocation = get_object_or_404(
        PaperAllocation,
        id=allocation_id
    )

    if request.method == "POST":

        checked_papers = request.POST.get("checked_papers", 0)

        try:
            checked_papers = int(checked_papers)
        except (ValueError, TypeError):
            checked_papers = 0

        # Checked papers cannot be greater than assigned papers
        if checked_papers < 0:
            checked_papers = 0

        if checked_papers > allocation.assigned_papers:
            checked_papers = allocation.assigned_papers

        allocation.checked_papers = checked_papers

        # Update status
        if allocation.checked_papers == 0:
            allocation.status = "ALLOCATED"

        elif allocation.checked_papers < allocation.assigned_papers:
            allocation.status = "IN_PROGRESS"

        else:
            allocation.status = "SUBMITTED"

        allocation.save()

        return redirect("allocations")

    return render(
        request,
        "evaluation/update_checked_papers.html",
        {
            "allocation": allocation,
        }
    )




def subjects(request):

    subjects = Subject.objects.select_related(
        "department"
    ).all()

    departments = Department.objects.all().order_by("name")

    return render(
        request,
        "evaluation/subjects.html",
        {
            "subjects": subjects,
            "departments": departments,
        }
    )



# ============================================================
# PAPER VIEWS
# ============================================================

    # ============================================================
    # PAPER VIEWS - PAPER CHECK
    # ============================================================

    # =========================================================
    # PAPER VIEWS - PAPER CHECK
    # =========================================================
    # =====================================================
# ============================================================
# PAPER VIEWS - PAPER CHECK
# ADD, LIST, EDIT, DELETE
# ============================================================

@login_required
def papers(request):

    if not request.user.is_superuser:
        messages.error(request, "Only Admin can access this page.")
        return redirect("admin_login")

    paper_list = (
        Paper.objects
        .select_related("subject", "subject__department")
        .order_by("-id")
    )

    return render(
        request,
        "evaluation/papers.html",
        {
            "papers": paper_list,
        }
    )


# ============================================================
# ADD PAPER
# ============================================================
@login_required
@staff_member_required
@require_http_methods(["GET", "POST"])
def add_paper(request):

    subjects_list = Subject.objects.select_related(
        "department"
    ).order_by(
        "course_type",
        "semester",
        "name"
    )

    if request.method == "POST":

        exam_name = request.POST.get("exam_name", "").strip()
        paper_name = request.POST.get("name", "").strip()
        paper_code = request.POST.get("paper_code", "").strip()
        academic_year = request.POST.get("academic_year", "").strip()

        subject_id = request.POST.get("subject")
        semester = request.POST.get("semester")
        course_type = request.POST.get("course_type", "").strip()

        paper_type = request.POST.get("paper_type", "").strip()
        exam_type = request.POST.get("exam_type", "").strip()

        total_marks = request.POST.get("total_marks")
        passing_marks = request.POST.get("passing_marks")
        total_papers = request.POST.get("total_papers")

        exam_date = request.POST.get("exam_date") or None
        checking_deadline = request.POST.get("end_date") or None

        errors = []

        if not exam_name:
            errors.append("Exam name is required.")

        if not paper_name:
            errors.append("Paper name is required.")

        if not paper_code:
            errors.append("Paper code is required.")

        if not academic_year:
            errors.append("Academic year is required.")

        if not subject_id:
            errors.append("Please select a subject.")

        if not semester:
            errors.append("Please select a semester.")

        if not paper_type:
            errors.append("Please select paper type.")

        if not exam_type:
            errors.append("Please select exam type.")

        subject = None

        if subject_id:
            try:
                subject = Subject.objects.select_related(
                    "department"
                ).get(pk=subject_id)

            except (Subject.DoesNotExist, ValueError):
                errors.append("Selected subject does not exist.")

        try:
            total_marks = int(total_marks)
            passing_marks = int(passing_marks)
            total_papers = int(total_papers)

            if total_marks <= 0:
                errors.append("Total marks must be greater than zero.")

            if passing_marks < 0 or passing_marks > total_marks:
                errors.append(
                    "Passing marks cannot exceed total marks."
                )

            if total_papers <= 0:
                errors.append(
                    "Total papers must be greater than zero."
                )

        except (TypeError, ValueError):
            errors.append(
                "Enter valid numbers for marks and total papers."
            )

        if subject:

            if str(subject.semester) != str(semester):
                errors.append(
                    "Selected semester does not match the subject."
                )

            if subject.course_type != course_type:
                errors.append(
                    "Selected course type does not match the subject."
                )

        if Paper.objects.filter(
            paper_code=paper_code
        ).exists():

            errors.append(
                "This paper code already exists. Please use another code."
            )

        if errors:

            for error in errors:
                messages.error(request, error)

            return render(
                request,
                "evaluation/add_paper.html",
                {
                    "subjects": subjects_list,
                    "form_data": request.POST,
                }
            )

        try:

            paper = Paper(
                exam_name=exam_name,
                paper_name=paper_name,
                paper_code=paper_code,
                academic_year=academic_year,
                subject=subject,
                semester=int(semester),
                course_type=course_type,
                paper_type=paper_type,
                exam_type=exam_type,
                total_marks=total_marks,
                passing_marks=passing_marks,
                total_papers=total_papers,
                exam_date=exam_date,
                checking_deadline=checking_deadline,
            )

            paper.save()

            messages.success(
                request,
                "Paper added successfully!"
            )

            return redirect("papers")

        except Exception as e:

            messages.error(
                request,
                f"Paper could not be saved: {str(e)}"
            )

    return render(
        request,
        "evaluation/add_paper.html",
        {
            "subjects": subjects_list,
        }
    )

# ============================================================
# EDIT PAPER
# ============================================================

@login_required
def edit_paper(request, paper_id):

    if not request.user.is_superuser:
        messages.error(request, "Only Admin can edit papers.")
        return redirect("admin_login")

    paper = get_object_or_404(
        Paper,
        id=paper_id
    )

    subjects_list = (
        Subject.objects
        .select_related("department")
        .order_by("course_type", "semester", "name")
    )

    if request.method == "POST":

        exam_name = request.POST.get("exam_name", "").strip()
        subject_id = request.POST.get("subject")
        semester = request.POST.get("semester")
        exam_date = request.POST.get("exam_date")
        total_papers = request.POST.get("total_papers")
        uploaded_file = request.FILES.get("uploaded_file")

        if not exam_name or not subject_id or not total_papers:
            messages.error(
                request,
                "Please fill all required fields."
            )

            return render(
                request,
                "evaluation/edit_paper.html",
                {
                    "paper": paper,
                    "subjects": subjects_list,
                }
            )

        try:
            total_papers = int(total_papers)

            if total_papers <= 0:
                raise ValueError

        except (ValueError, TypeError):
            messages.error(
                request,
                "Total papers must be greater than zero."
            )

            return render(
                request,
                "evaluation/edit_paper.html",
                {
                    "paper": paper,
                    "subjects": subjects_list,
                }
            )

        subject = get_object_or_404(
            Subject,
            id=subject_id
        )

        paper.exam_name = exam_name
        paper.subject = subject
        paper.semester = semester or subject.semester
        paper.total_papers = total_papers

        if exam_date:
            paper.exam_date = exam_date

        if uploaded_file:
            paper.uploaded_file = uploaded_file

        try:
            paper.save()

            messages.success(
                request,
                "Paper updated successfully."
            )

            return redirect("papers")

        except Exception as e:
            messages.error(
                request,
                f"Paper could not be updated: {e}"
            )

    return render(
        request,
        "evaluation/edit_paper.html",
        {
            "paper": paper,
            "subjects": subjects_list,
        }
    )


# ============================================================
# DELETE PAPER
# ============================================================

@login_required
@require_POST
def delete_paper(request, paper_id):

    if not request.user.is_superuser:
        messages.error(request, "Only Admin can delete papers.")
        return redirect("admin_login")

    paper = get_object_or_404(
        Paper,
        id=paper_id
    )

    try:
        paper.delete()

        messages.success(
            request,
            "Paper deleted successfully."
        )

    except Exception as e:
        messages.error(
            request,
            f"Paper could not be deleted: {e}"
        )

    return redirect("papers")




# ============================================================
# TEACHER DASHBOARD
# ============================================================

@login_required
def teacher_dashboard(request):

    if request.user.is_superuser:
        return redirect("dashboard")

    # =========================================================
    # LOGGED-IN TEACHER
    # =========================================================

    teacher = get_object_or_404(
        Teacher,
        user=request.user,
        is_active=True
    )

    # =========================================================
    # TEACHER'S DEPARTMENT
    # =========================================================

    department = teacher.department

    # =========================================================
    # SUBJECT REQUESTS
    # ONLY LOGGED-IN TEACHER + HIS/HER DEPARTMENT
    # =========================================================

    subject_requests = (
        TeacherSubjectRequest.objects
        .filter(
            teacher=teacher,
            subject__department=department
        )
        .select_related(
            "subject",
            "subject__department"
        )
        .order_by("-created_at")
    )

    # =========================================================
    # TEACHER ALLOCATIONS
    # ONLY LOGGED-IN TEACHER + HIS/HER DEPARTMENT
    # =========================================================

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
        .order_by("-allocated_at")
    )

    # =========================================================
    # TOTAL ALLOCATED PAPERS
    # =========================================================

    total_allocated = (
        allocations.aggregate(
            total=Sum("assigned_papers")
        )["total"] or 0
    )

    # =========================================================
    # TOTAL CHECKED PAPERS
    # =========================================================

    total_checked = (
        allocations.aggregate(
            total=Sum("checked_papers")
        )["total"] or 0
    )

    # =========================================================
    # TOTAL PENDING PAPERS
    # =========================================================

    total_pending = (
        total_allocated - total_checked
    )

    # =========================================================
    # DASHBOARD CONTEXT
    # =========================================================

    context = {

        "teacher": teacher,

        "department": department,

        "subject_requests": subject_requests,

        "allocations": allocations,

        "total_allocated": total_allocated,

        "total_checked": total_checked,

        "total_pending": total_pending,

    }

    # =========================================================
    # TEACHER DASHBOARD
    # =========================================================

    return render(
        request,
        "evaluation/teacher_dashboard.html",
        context
    )
# ============================================================
# TEACHER ASSIGNED PAPERS
# ============================================================

@login_required
def teacher_papers(request):

    if request.user.is_superuser:
        return redirect("dashboard")

    teacher = get_object_or_404(
        Teacher,
        user=request.user,
        is_active=True
    )

    allocations = (
        PaperAllocation.objects
        .filter(
            teacher=teacher,
            paper__subject__department=teacher.department
        )
        .select_related(
            "paper",
            "paper__subject",
            "paper__subject__department"
        )
        .order_by("-allocated_at")
    )

    return render(
        request,
        "evaluation/teacher_papers.html",
        {
            "teacher": teacher,
            "allocations": allocations,
        }
    )


# ============================================================
# TEACHER UPDATE CHECKED PAPERS
# ============================================================

@login_required
@require_POST
def teacher_update_checked_papers(
    request,
    allocation_id
):

    if request.user.is_superuser:
        return redirect("dashboard")

    teacher = get_object_or_404(
        Teacher,
        user=request.user,
        is_active=True
    )

    # Important:
    # Allocation must belong to logged-in teacher
    # AND paper must belong to teacher's department

    allocation = get_object_or_404(
        PaperAllocation.objects.select_related(
            "paper",
            "paper__subject",
            "paper__subject__department"
        ),
        id=allocation_id,
        teacher=teacher,
        paper__subject__department=teacher.department
    )

    # Already submitted or approved records cannot be
    # edited by the teacher

    if allocation.status in [
        "SUBMITTED",
        "VERIFICATION",
        "APPROVED",
        "COMPLETED"
    ]:

        messages.error(
            request,
            "This allocation has already been submitted "
            "or approved and cannot be edited."
        )

        return redirect("teacher_papers")

    checked_papers = request.POST.get(
        "checked_papers"
    )

    try:

        checked_papers = int(checked_papers)

    except (ValueError, TypeError):

        messages.error(
            request,
            "Please enter a valid checked paper count."
        )

        return redirect("teacher_papers")

    if checked_papers < 0:

        messages.error(
            request,
            "Checked papers cannot be negative."
        )

        return redirect("teacher_papers")

    if checked_papers > allocation.assigned_papers:

        messages.error(
            request,
            "Checked papers cannot exceed assigned papers."
        )

        return redirect("teacher_papers")

    allocation.checked_papers = checked_papers

    if checked_papers == 0:

        allocation.status = "ALLOCATED"

    elif checked_papers < allocation.assigned_papers:

        allocation.status = "IN_PROGRESS"

    else:

        allocation.status = "SUBMITTED"

        allocation.submitted_at = timezone.now()
    allocation.save()

    messages.success(
        request,
        "Checking progress updated successfully."
    )

    return redirect("teacher_papers")




from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from io import BytesIO

from .models import Payment


@login_required
def download_payment_receipt(request, payment_id):

    from io import BytesIO
    from django.http import HttpResponse
    from django.shortcuts import get_object_or_404
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4

    # Get payment using actual model relations
    payment = get_object_or_404(
        Payment.objects.select_related(
            "teacher",
            "allowance"
        ),
        pk=payment_id
    )

    # Teacher can download only their own receipt
    if not request.user.is_superuser:

        try:
            teacher_profile = request.user.teacher
        except Exception:
            return HttpResponse(
                "Teacher profile not found.",
                status=403
            )

        if payment.teacher_id != teacher_profile.id:
            return HttpResponse(
                "You are not allowed to download this receipt.",
                status=403
            )

    teacher = payment.teacher
    allowance = payment.allowance

    # Get receipt number
    receipt_number = f"PC-{payment.pk:06d}"

    # Get checked papers and amount from allowance
    checked_papers = getattr(
        allowance,
        "checked_papers",
        0
    ) or 0

    amount = getattr(
        payment,
        "amount",
        None
    )

    if amount is None:
        amount = getattr(
            payment,
            "total_amount",
            None
        )

    if amount is None:
        amount = getattr(
            allowance,
            "amount",
            0
        )

    amount = amount or 0

    # Get payment date
    payment_date = getattr(
        payment,
        "payment_date",
        None
    )

    if payment_date is None:
        payment_date = getattr(
            payment,
            "date",
            None
        )

    if payment_date is None:
        payment_date = getattr(
            payment,
            "created_at",
            None
        )

    if payment_date:
        payment_date = payment_date.strftime("%d-%m-%Y")
    else:
        payment_date = "-"

    status = getattr(
        payment,
        "status",
        "Pending"
    ) or "Pending"

    # Create PDF
    buffer = BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=A4
    )

    width, height = A4

    # Heading
    pdf.setFont("Helvetica-Bold", 22)

    pdf.drawCentredString(
        width / 2,
        height - 70,
        "PAPERCHECK"
    )

    pdf.setFont("Helvetica-Bold", 16)

    pdf.drawCentredString(
        width / 2,
        height - 100,
        "PAYMENT RECEIPT"
    )

    pdf.line(
        50,
        height - 120,
        width - 50,
        height - 120
    )

    y = height - 165

    def draw_row(label, value):

        nonlocal y

        pdf.setFont("Helvetica-Bold", 11)

        pdf.drawString(
            60,
            y,
            str(label)
        )

        pdf.setFont("Helvetica", 11)

        pdf.drawString(
            240,
            y,
            str(value if value is not None else "-")[:60]
        )

        y -= 32

    # Receipt details
    draw_row(
        "Receipt Number:",
        receipt_number
    )

    draw_row(
        "Teacher Name:",
        getattr(teacher, "name", "-")
    )

    draw_row(
        "Employee ID:",
        getattr(teacher, "employee_id", "-")
    )

    draw_row(
        "Checked Papers:",
        checked_papers
    )

    draw_row(
        "Rate Per Paper:",
        "Rs. 6"
    )

    draw_row(
        "Total Allowance:",
        f"Rs. {amount}"
    )

    draw_row(
        "Payment Date:",
        payment_date
    )

    draw_row(
        "Payment Status:",
        status
    )

    # Footer
    pdf.line(
        50,
        150,
        width - 50,
        150
    )

    pdf.setFont("Helvetica", 10)

    pdf.drawCentredString(
        width / 2,
        125,
        "PaperCheck - College Paper Evaluation System"
    )

    pdf.drawCentredString(
        width / 2,
        105,
        "Computer-generated receipt"
    )

    pdf.showPage()
    pdf.save()

    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="PaperCheck_Receipt_{payment.pk}.pdf"'
    )

    return response



@login_required
def teacher_subjects(request):
    """
    Teacher My Subjects page

    Flow:
    - Approved subjects -> teacher.subjects
    - Available subjects -> only teacher's department subjects
    - Pending requests -> Apply button dobara nahi dikhana
    - Rejected requests -> subject dobara apply kar sakte hain
    """

    # ---------------------------------------------------------
    # GET LOGGED-IN TEACHER
    # ---------------------------------------------------------

    try:
        teacher = Teacher.objects.select_related(
            "user",
            "department"
        ).get(user=request.user)

    except Teacher.DoesNotExist:
        messages.error(
            request,
            "Teacher profile not found."
        )

        return redirect("teacher_dashboard")


    # ---------------------------------------------------------
    # APPROVED SUBJECTS
    # ---------------------------------------------------------

    approved_subjects = (
        teacher.subjects
        .select_related("department")
        .order_by(
            "course_type",
            "semester",
            "name"
        )
    )


    # ---------------------------------------------------------
    # PENDING REQUEST SUBJECT IDs
    # ---------------------------------------------------------

    pending_request_subject_ids = (
        TeacherSubjectRequest.objects
        .filter(
            teacher=teacher,
            status="PENDING"
        )
        .values_list(
            "subject_id",
            flat=True
        )
    )


    # ---------------------------------------------------------
    # AVAILABLE SUBJECTS
    #
    # Only subjects belonging to teacher's department
    #
    # Approved subjects are excluded.
    # Pending subjects are excluded.
    #
    # Rejected subjects remain available so teacher can
    # apply again.
    # ---------------------------------------------------------

    available_subjects = Subject.objects.filter(
        department=teacher.department
    ).exclude(
        id__in=approved_subjects.values_list(
            "id",
            flat=True
        )
    ).exclude(
        id__in=pending_request_subject_ids
    ).select_related(
        "department"
    ).order_by(
        "course_type",
        "semester",
        "name"
    )


    # ---------------------------------------------------------
    # REQUEST STATUS FOR EACH AVAILABLE SUBJECT
    #
    # This is useful in template if needed.
    # ---------------------------------------------------------

    rejected_subject_ids = (
        TeacherSubjectRequest.objects
        .filter(
            teacher=teacher,
            status="REJECTED"
        )
        .values_list(
            "subject_id",
            flat=True
        )
    )


    # ---------------------------------------------------------
    # COUNTS
    # ---------------------------------------------------------

    approved_count = approved_subjects.count()

    available_count = available_subjects.count()

    pending_count = (
        TeacherSubjectRequest.objects
        .filter(
            teacher=teacher,
            status="PENDING"
        )
        .count()
    )


    # ---------------------------------------------------------
    # CONTEXT
    # ---------------------------------------------------------

    context = {

        "teacher": teacher,

        # Already approved subjects
        "approved_subjects": approved_subjects,

        # Subjects available for requesting
        "available_subjects": available_subjects,

        # Rejected subjects can be requested again
        "rejected_subject_ids": rejected_subject_ids,

        # Counts
        "approved_count": approved_count,

        "available_count": available_count,

        "pending_count": pending_count,

    }


    return render(
        request,
        "teacher/subjects.html",
        context
    )


@login_required
def apply_subject(request, subject_id):

    # ---------------------------------------------------------
    # ONLY POST REQUEST ALLOWED
    # ---------------------------------------------------------

    if request.method != "POST":
        return redirect("teacher_subjects")


    # ---------------------------------------------------------
    # GET TEACHER
    # ---------------------------------------------------------

    try:
        teacher = Teacher.objects.select_related(
            "user",
            "department"
        ).get(
            user=request.user
        )

    except Teacher.DoesNotExist:

        messages.error(
            request,
            "Teacher profile not found."
        )

        return redirect("teacher_dashboard")


    # ---------------------------------------------------------
    # GET SUBJECT
    # ---------------------------------------------------------

    try:
        subject = Subject.objects.select_related(
            "department"
        ).get(
            id=subject_id
        )

    except Subject.DoesNotExist:

        messages.error(
            request,
            "Subject not found."
        )

        return redirect("teacher_subjects")


    # ---------------------------------------------------------
    # DEPARTMENT CHECK
    #
    # Teacher can request only subjects from
    # his/her own department.
    # ---------------------------------------------------------

    if not teacher.department:

        messages.error(
            request,
            "Your department is not assigned."
        )

        return redirect("teacher_subjects")


    if subject.department_id != teacher.department_id:

        messages.error(
            request,
            "You can request subjects only from your department."
        )

        return redirect("teacher_subjects")


    # ---------------------------------------------------------
    # ALREADY APPROVED?
    # ---------------------------------------------------------

    if teacher.subjects.filter(
        id=subject.id
    ).exists():

        messages.warning(
            request,
            "This subject is already approved for you."
        )

        return redirect("teacher_subjects")


    # ---------------------------------------------------------
    # CHECK EXISTING REQUEST
    # ---------------------------------------------------------

    existing_request = (
        TeacherSubjectRequest.objects
        .filter(
            teacher=teacher,
            subject=subject
        )
        .first()
    )


    # ---------------------------------------------------------
    # PENDING REQUEST ALREADY EXISTS
    # ---------------------------------------------------------

    if existing_request:

        if existing_request.status == "PENDING":

            messages.warning(
                request,
                "You have already requested this subject. Please wait for Admin approval."
            )

            return redirect("teacher_subjects")


        # -----------------------------------------------------
        # REJECTED REQUEST
        #
        # Allow teacher to apply again.
        # -----------------------------------------------------

        if existing_request.status == "REJECTED":

            existing_request.status = "PENDING"

            existing_request.admin_remark = ""

            existing_request.save(
                update_fields=[
                    "status",
                    "admin_remark"
                ]
            )

            messages.success(
                request,
                "Subject request submitted again successfully."
            )

            return redirect("teacher_subjects")


        # -----------------------------------------------------
        # APPROVED REQUEST
        # -----------------------------------------------------

        if existing_request.status == "APPROVED":

            messages.warning(
                request,
                "This subject is already approved."
            )

            return redirect("teacher_subjects")


    # ---------------------------------------------------------
    # CREATE NEW REQUEST
    # ---------------------------------------------------------

    TeacherSubjectRequest.objects.create(

        teacher=teacher,

        subject=subject,

        status="PENDING"

    )


    # ---------------------------------------------------------
    # SUCCESS MESSAGE
    # ---------------------------------------------------------

    messages.success(
        request,
        f"Request for '{subject.name}' submitted successfully."
    )


    return redirect("teacher_subjects")


