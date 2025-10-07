from django.urls import path
from django.http import HttpResponse
from .views import (
    DepartmentCreateView,
    EmployeeCreateView,
    SetBaseSalaryView,
    LeaveUpdateView,
    CalculateSalaryView,
    DepartmentHighEarnersView,
    MonthHighEarnersView,
)

# Simple home view
def home(request):
    return HttpResponse("Welcome to the Employee Management System")

urlpatterns = [
    path("", home, name="home"),  # <-- Root URL
    path("departments/", DepartmentCreateView.as_view(), name="department-create"),
    path("employees/", EmployeeCreateView.as_view(), name="employee-create"),
    path("employees/<int:id>/set_base_salary/", SetBaseSalaryView.as_view(), name="employee-set-base-salary"),
    path("leaves/<int:employee_id>/", LeaveUpdateView.as_view(), name="leave-update"),
    path("leaves/<int:employee_id>/calculate_salary/", CalculateSalaryView.as_view(), name="calculate-salary"),
    path("departments/<int:id>/high_earners/", DepartmentHighEarnersView.as_view(), name="department-high-earners"),
    path("high_earners/month/", MonthHighEarnersView.as_view(), name="month-high-earners"),
]


