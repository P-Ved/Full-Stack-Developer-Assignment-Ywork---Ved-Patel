from rest_framework import serializers
from .models import Department, Employee, LeaveApplication


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name"]


class EmployeeSerializer(serializers.ModelSerializer):
    # Accept "departmentId" in POST requests but map to "department" in the model
    departmentId = serializers.PrimaryKeyRelatedField(
        source="department", queryset=Department.objects.all()
    )

    class Meta:
        model = Employee
        # Expose only id, name, and departmentId; hide baseSalary from this serializer's output
        fields = ["id", "name", "departmentId"]


class LeaveApplicationSerializer(serializers.ModelSerializer):
    # Accept "employeeId" in POST requests
    employeeId = serializers.PrimaryKeyRelatedField(
        source="employee", queryset=Employee.objects.all()
    )

    class Meta:
        model = LeaveApplication
        fields = [
            "id",
            "employeeId",
            "month",
            "year",
            "leave_count",
            "payable_salary",
        ]
        read_only_fields = ["payable_salary"]
