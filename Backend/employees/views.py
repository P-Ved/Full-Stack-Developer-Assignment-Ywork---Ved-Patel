from typing import Any

from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Department, Employee, LeaveApplication
from .serializers import (
    DepartmentSerializer,
    EmployeeSerializer,
    LeaveApplicationSerializer,
)


class DepartmentCreateView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = DepartmentSerializer(data=request.data)
        if serializer.is_valid():
            dept = serializer.save()
            return Response(DepartmentSerializer(dept).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class EmployeeCreateView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = EmployeeSerializer(data=request.data)
        if serializer.is_valid():
            employee = serializer.save()
            return Response(EmployeeSerializer(employee).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SetBaseSalaryView(APIView):
    def post(self, request, id: int, *args, **kwargs):
        employee = get_object_or_404(Employee, pk=id)
        base_salary = request.data.get("baseSalary")
        if base_salary is None:
            return Response({"detail": "baseSalary is required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            employee.baseSalary = float(base_salary)
        except (TypeError, ValueError):
            return Response({"detail": "baseSalary must be a number"}, status=status.HTTP_400_BAD_REQUEST)
        employee.save(update_fields=["baseSalary"])
        return Response(EmployeeSerializer(employee).data, status=status.HTTP_200_OK)


class LeaveUpdateView(APIView):
    # PUT /leaves/{employee_id}/ with body: { month, year, increment }
    def put(self, request, employee_id: int, *args, **kwargs):
        employee = get_object_or_404(Employee, pk=employee_id)
        month = request.data.get("month")
        year = request.data.get("year")
        increment = request.data.get("increment", 1)

        try:
            month = int(month)
            year = int(year)
            increment = int(increment)
        except (TypeError, ValueError):
            return Response({"detail": "month, year and increment must be integers"}, status=status.HTTP_400_BAD_REQUEST)

        leave_app, _created = LeaveApplication.objects.get_or_create(
            employee=employee, month=month, year=year
        )
        leave_app.leave_count = F("leave_count") + increment
        leave_app.save(update_fields=["leave_count"])
        leave_app.refresh_from_db()

        # Recalculate payable salary after leave change
        leave_app.calculate_payable_salary()
        leave_app.save(update_fields=["payable_salary"])

        return Response(LeaveApplicationSerializer(leave_app).data)


class CalculateSalaryView(APIView):
    # POST /leaves/{employee_id}/calculate_salary/ with body: { month, year }
    def post(self, request, employee_id: int, *args, **kwargs):
        employee = get_object_or_404(Employee, pk=employee_id)
        month = request.data.get("month")
        year = request.data.get("year")

        try:
            month = int(month)
            year = int(year)
        except (TypeError, ValueError):
            return Response({"detail": "month and year must be integers"}, status=status.HTTP_400_BAD_REQUEST)

        leave_app, _created = LeaveApplication.objects.get_or_create(
            employee=employee, month=month, year=year
        )
        leave_app.calculate_payable_salary()
        leave_app.save(update_fields=["payable_salary"])
        return Response({
            "employee": employee.id,
            "month": month,
            "year": year,
            "baseSalary": employee.baseSalary,
            "leave_count": leave_app.leave_count,
            "payable_salary": leave_app.payable_salary,
        })


class DepartmentHighEarnersView(APIView):
    # GET /departments/{id}/high_earners/?month=MM&year=YYYY
    def get(self, request, id: int, *args, **kwargs):
        department = get_object_or_404(Department, pk=id)
        # Accept from query params OR JSON body
        month = request.query_params.get("month") or request.data.get("month")
        year = request.query_params.get("year") or request.data.get("year")

        try:
            month = int(month)
            year = int(year)
        except (TypeError, ValueError):
            return Response({"detail": "month and year are required and must be integers (in query params or JSON body)"}, status=status.HTTP_400_BAD_REQUEST)

        # Compute payable salary for each employee in the department for the given month/year
        employees = Employee.objects.filter(department=department)
        employee_payables: list[dict[str, Any]] = []
        for emp in employees:
            leave_app, _ = LeaveApplication.objects.get_or_create(employee=emp, month=month, year=year)
            # Ensure payable salary reflects current data
            leave_app.calculate_payable_salary()
            leave_app.save(update_fields=["payable_salary"])
            employee_payables.append({
                "employee": emp,
                "payable_salary": leave_app.payable_salary,
                "leave_count": leave_app.leave_count,
            })

        # Determine top 3 unique payable salaries
        unique_top: list[float] = []
        for item in sorted(employee_payables, key=lambda x: x["payable_salary"], reverse=True):
            ps = item["payable_salary"]
            if ps not in unique_top:
                unique_top.append(ps)
            if len(unique_top) == 3:
                break

        # Filter to employees whose payable salary is in the top unique set
        top_employees: list[dict[str, Any]] = []
        for item in employee_payables:
            if item["payable_salary"] in unique_top:
                data = EmployeeSerializer(item["employee"]).data
                data["payable_salary"] = item["payable_salary"]
                data["leave_count"] = item["leave_count"]
                top_employees.append(data)

        # Sort response by payable_salary desc
        top_employees.sort(key=lambda x: x["payable_salary"], reverse=True)
        return Response({"department": department.id, "month": month, "year": year, "employees": top_employees})


class MonthHighEarnersView(APIView):
    # GET /high_earners/month/?month=MM&year=YYYY
    def get(self, request, *args, **kwargs):
        # Accept from query params OR JSON body
        month = request.query_params.get("month") or request.data.get("month")
        year = request.query_params.get("year") or request.data.get("year")

        try:
            month = int(month)
            year = int(year)
        except (TypeError, ValueError):
            return Response({"detail": "month and year are required and must be integers (in query params or JSON body)"}, status=status.HTTP_400_BAD_REQUEST)

        # Compute payable salary for each employee for the given month/year
        employees = Employee.objects.all()
        employee_payables: list[dict[str, Any]] = []
        for emp in employees:
            leave_app, _ = LeaveApplication.objects.get_or_create(employee=emp, month=month, year=year)
            leave_app.calculate_payable_salary()
            leave_app.save(update_fields=["payable_salary"])
            employee_payables.append({
                "employee": emp,
                "payable_salary": leave_app.payable_salary,
                "leave_count": leave_app.leave_count,
            })

        # Determine top 3 unique payable salaries for the month
        unique_top: list[float] = []
        for item in sorted(employee_payables, key=lambda x: x["payable_salary"], reverse=True):
            ps = item["payable_salary"]
            if ps not in unique_top:
                unique_top.append(ps)
            if len(unique_top) == 3:
                break

        # Build response including payable info, filtered to high earners
        response_employees: list[dict[str, Any]] = []
        for item in employee_payables:
            if item["payable_salary"] in unique_top:
                data = EmployeeSerializer(item["employee"]).data
                data["payable_salary"] = item["payable_salary"]
                data["leave_count"] = item["leave_count"]
                response_employees.append(data)

        response_employees.sort(key=lambda x: x["payable_salary"], reverse=True)
        return Response({"month": month, "year": year, "employees": response_employees})



