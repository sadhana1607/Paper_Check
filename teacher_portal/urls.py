from django.urls import path
from . import views


urlpatterns = [

    # =====================================================
    # TEACHER LOGIN
    # =====================================================

    path(
        "login/",
        views.teacher_login,
        name="teacher_login"
    ),

    # =====================================================
    # TEACHER DASHBOARD
    # =====================================================

    path(
        "",
        views.teacher_dashboard,
        name="teacher_dashboard"
    ),

    # =====================================================
    # MY SUBJECTS
    # =====================================================

    path(
        "subjects/",
        views.teacher_subjects,
        name="teacher_subjects"
    ),

    # Apply for Subject
    path(
        "subjects/<int:subject_id>/apply/",
        views.apply_subject,
        name="apply_subject"
    ),

    # =====================================================
    # SUBJECT REQUESTS
    # =====================================================

    path(
        "requests/",
        views.teacher_requests,
        name="teacher_requests"
    ),

    # =====================================================
    # PAPER ALLOCATIONS
    # =====================================================

    path(
        "allocations/",
        views.teacher_allocations,
        name="teacher_allocations"
    ),

    # =====================================================
    # CHECKING
    # =====================================================

    path(
        "allocations/<int:allocation_id>/checking/",
        views.teacher_checking,
        name="teacher_checking"
    ),

    # Update Checking Progress
    path(
        "allocations/<int:allocation_id>/checking/update/",
        views.update_teacher_checking,
        name="update_teacher_checking"
    ),

    # Submit Checking
    path(
        "allocations/<int:allocation_id>/submit/",
        views.submit_checking,
        name="submit_checking"
    ),

    # =====================================================
    # PAYMENTS
    # =====================================================

    path(
        "payments/",
        views.teacher_payments,
        name="teacher_payments"
    ),

    # =====================================================
    # LOGOUT
    # =====================================================

    path(
        "logout/",
        views.teacher_logout,
        name="teacher_logout"
    ),

]