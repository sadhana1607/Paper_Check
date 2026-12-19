from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from evaluation.models import Subject, Department


# =========================================================
# SUBJECT LIST
# =========================================================

@login_required
def subjects(request):

    subject_list = Subject.objects.select_related(
        "department"
    ).order_by(
        "department__name",
        "semester",
        "name"
    )

    context = {
        "subjects": subject_list,
    }

    return render(
        request,
        "subject_portal/subjects.html",
        context
    )


# =========================================================
# ADD SUBJECT
# =========================================================

@login_required
def add_subject(request):

    departments = Department.objects.all().order_by("name")

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        code = request.POST.get("code", "").strip()
        department_id = request.POST.get("department")
        semester = request.POST.get("semester")
        max_marks = request.POST.get("max_marks")

        # -----------------------------
        # Validation
        # -----------------------------

        if not name:
            messages.error(
                request,
                "Subject name is required."
            )

            return render(
                request,
                "subject_portal/add_subject.html",
                {"departments": departments}
            )

        if not code:
            messages.error(
                request,
                "Subject code is required."
            )

            return render(
                request,
                "subject_portal/add_subject.html",
                {"departments": departments}
            )

        if not department_id:
            messages.error(
                request,
                "Please select a department."
            )

            return render(
                request,
                "subject_portal/add_subject.html",
                {"departments": departments}
            )

        if not semester:
            messages.error(
                request,
                "Semester is required."
            )

            return render(
                request,
                "subject_portal/add_subject.html",
                {"departments": departments}
            )

        if not max_marks:
            max_marks = 100

        # -----------------------------
        # Check duplicate code
        # -----------------------------

        if Subject.objects.filter(
            code=code
        ).exists():

            messages.error(
                request,
                "Subject code already exists."
            )

            return render(
                request,
                "subject_portal/add_subject.html",
                {"departments": departments}
            )

        # -----------------------------
        # Department
        # -----------------------------

        department = get_object_or_404(
            Department,
            id=department_id
        )

        # -----------------------------
        # Create Subject
        # -----------------------------

        Subject.objects.create(

            name=name,

            code=code,

            department=department,

            semester=int(semester),

            max_marks=int(max_marks)

        )

        messages.success(
            request,
            "Subject added successfully."
        )

        return redirect("subjects")


    return render(
        request,
        "subject_portal/add_subject.html",
        {
            "departments": departments
        }
    )


# =========================================================
# EDIT SUBJECT
# =========================================================

@login_required
def edit_subject(request, subject_id):

    subject = get_object_or_404(
        Subject,
        id=subject_id
    )

    departments = Department.objects.all().order_by("name")

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        code = request.POST.get("code", "").strip()
        department_id = request.POST.get("department")
        semester = request.POST.get("semester")
        max_marks = request.POST.get("max_marks")

        if not name or not code or not department_id:
            messages.error(
                request,
                "Please fill all required fields."
            )

            return render(
                request,
                "subject_portal/add_subject.html",
                {
                    "subject": subject,
                    "departments": departments
                }
            )

        if Subject.objects.filter(
            code=code
        ).exclude(
            id=subject.id
        ).exists():

            messages.error(
                request,
                "Another subject already uses this code."
            )

            return render(
                request,
                "subject_portal/add_subject.html",
                {
                    "subject": subject,
                    "departments": departments
                }
            )

        department = get_object_or_404(
            Department,
            id=department_id
        )

        subject.name = name
        subject.code = code
        subject.department = department
        subject.semester = int(semester)
        subject.max_marks = int(max_marks or 100)

        subject.save()

        messages.success(
            request,
            "Subject updated successfully."
        )

        return redirect("subjects")

    return render(
        request,
        "subject_portal/add_subject.html",
        {
            "subject": subject,
            "departments": departments
        }
    )


# =========================================================
# DELETE SUBJECT
# =========================================================

@login_required
def delete_subject(request, subject_id):

    subject = get_object_or_404(
        Subject,
        id=subject_id
    )

    if request.method == "POST":

        subject.delete()

        messages.success(
            request,
            "Subject deleted successfully."
        )

    return redirect("subjects")