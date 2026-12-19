from django.urls import path

from . import views


urlpatterns = [

    # =========================================================
    # ADMIN LOGIN / LOGOUT
    # =========================================================

    path(
        "login/",
        views.admin_login,
        name="admin_login"
    ),

    path(
        "logout/",
        views.admin_logout,
        name="admin_logout"
    ),


    # =========================================================
    # ADMIN DASHBOARD
    # =========================================================

    path(
        "dashboard/",
        views.dashboard,
        name="dashboard"
    ),


    # =========================================================
    # DEPARTMENTS
    # =========================================================

    path(
        "departments/",
        views.departments,
        name="departments"
    ),

    path(
        "departments/add/",
        views.add_department,
        name="add_department"
    ),

    path(
        "departments/<int:department_id>/edit/",
        views.edit_department,
        name="edit_department"
    ),

    path(
        "departments/<int:department_id>/delete/",
        views.delete_department,
        name="delete_department"
    ),


    # =========================================================
    # SUBJECTS
    # =========================================================

    path(
        "subjects/",
        views.subjects,
        name="subjects"
    ),

    path(
        "subjects/add/",
        views.add_subject,
        name="add_subject"
    ),

    path(
        "subjects/<int:subject_id>/edit/",
        views.edit_subject,
        name="edit_subject"
    ),

    path(
        "subjects/<int:subject_id>/delete/",
        views.delete_subject,
        name="delete_subject"
    ),


    # =========================================================
    # TEACHERS
    # =========================================================

    path(
        "teachers/",
        views.teachers,
        name="teachers"
    ),

    path(
        "teachers/add/",
        views.add_teacher,
        name="add_teacher"
    ),

    path(
        "teachers/<int:teacher_id>/edit/",
        views.edit_teacher,
        name="edit_teacher"
    ),

    path(
        "teachers/<int:teacher_id>/delete/",
        views.delete_teacher,
        name="delete_teacher"
    ),


    # =========================================================
    # TEACHER SUBJECT REQUESTS
    # Teacher applies -> Admin approves/rejects
    # =========================================================

    path(
        "subject-requests/",
        views.subject_requests,
        name="subject_requests"
    ),

    path(
        "subject-requests/<int:request_id>/approve/",
        views.approve_subject_request,
        name="approve_subject_request"
    ),

    path(
        "subject-requests/<int:request_id>/reject/",
        views.reject_subject_request,
        name="reject_subject_request"
    ),


    # =========================================================
    # PAPERS
    # =========================================================

    path(
        "papers/",
        views.papers,
        name="papers"
    ),

    path(
        "papers/add/",
        views.add_paper,
        name="add_paper"
    ),

    path(
        "papers/<int:paper_id>/edit/",
        views.edit_paper,
        name="edit_paper"
    ),

    path(
        "papers/<int:paper_id>/delete/",
        views.delete_paper,
        name="delete_paper"
    ),


    # =========================================================
    # PAPER ALLOCATIONS
    # Admin assigns papers to approved teachers
    # =========================================================

    path(
        "allocations/",
        views.allocations,
        name="allocations"
    ),

    path(
        "allocations/add/",
        views.add_allocation,
        name="add_allocation"
    ),

    path(
        "allocations/<int:allocation_id>/edit/",
        views.edit_allocation,
        name="edit_allocation"
    ),

    path(
        "allocations/<int:allocation_id>/delete/",
        views.delete_allocation,
        name="delete_allocation"
    ),

    path(
        "allocations/<int:allocation_id>/checking/",
        views.update_checked_papers,
        name="update_checked_papers"
    ),


    # =========================================================
    # VERIFICATION
    # Admin verifies teacher's checking
    # =========================================================

    path(
        "verification/",
        views.verification,
        name="verification"
    ),

    path(
        "verification/<int:allocation_id>/approve/",
        views.approve_checking,
        name="approve_checking"
    ),

    path(
        "verification/<int:allocation_id>/reject/",
        views.reject_checking,
        name="reject_checking"
    ),


    # =========================================================
    # ALLOWANCE
    # ₹6 PER CHECKED PAPER
    # =========================================================

    path(
        "allowances/",
        views.allowances,
        name="allowances"
    ),

    path(
        "allowances/create/<int:allocation_id>/",
        views.create_allowance,
        name="create_allowance"
    ),

    path(
        "allowances/<int:allowance_id>/approve/",
        views.approve_allowance,
        name="approve_allowance"
    ),

    path(
        "allowances/<int:allowance_id>/pay/",
        views.pay_allowance,
        name="pay_allowance"
    ),


    # =========================================================
    # PAYMENTS
    # =========================================================

    path(
        "payments/",
        views.payments,
        name="payments"
    ),

path("bulk-import/", views.bulk_import, name="bulk_import"),

path(
    "departments/import/",
    views.import_departments,
    name="import_departments"
),

path(
    "teachers/import/",
    views.import_teachers,
    name="import_teachers"
),


path(
    "subjects/import/",
    views.import_subjects,
    name="import_subjects"
),

    path(
        'departments/<int:department_id>/',
        views.department_details,
        name='department_details'
    ),

    # =========================================================
    # TEACHER PANEL
    # =========================================================

    path(
        "teacher/dashboard/",
        views.teacher_dashboard,
        name="teacher_dashboard"
    ),

    path(
        "teacher/my-papers/",
        views.teacher_papers,
        name="teacher_papers"
    ),

    path(
        "teacher/papers/<int:allocation_id>/update/",
        views.teacher_update_checked_papers,
        name="teacher_update_checked_papers"
    ),

path(
        "payments/<int:payment_id>/download/",
        views.download_payment_receipt,
        name="download_payment_receipt"
    ),
]




# =========================================================
# TEACHER SUBJECTS
# =========================================================

path(
    "teacher/subjects/",
    views.teacher_subjects,
    name="teacher_subjects"
),

path(
    "teacher/subjects/<int:subject_id>/apply/",
    views.apply_subject,
    name="apply_subject"
),


path(
    "allocations/auto/",
    views.auto_allocate,
    name="auto_allocate"
),