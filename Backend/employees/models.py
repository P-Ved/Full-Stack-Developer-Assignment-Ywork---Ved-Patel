from __future__ import annotations

from django.db import models


class Department(models.Model):
    # Simple department with a name
    name = models.CharField(max_length=255, unique=True)

    def __str__(self) -> str:  # pragma: no cover - convenience only
        return self.name

class Employee(models.Model):
    name = models.CharField(max_length=255)
    baseSalary = models.FloatField(default=0.0)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="employees")


    def __str__(self) -> str:  # pragma: no cover - convenience only
        return f"{self.name} ({self.department.name})"


class LeaveApplication(models.Model):
    # Track leaves per employee, month, and year
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="leaves")
    month = models.IntegerField()  # Store month as integer for easier querying (1-12)
    year = models.IntegerField()
    leave_count = models.IntegerField(default=0)
    payable_salary = models.FloatField(default=0.0)

    class Meta:
        unique_together = ("employee", "month", "year")

    def __str__(self) -> str:  # pragma: no cover - convenience only
        return f"{self.employee.name} {self.month}/{self.year}"

    def calculate_payable_salary(self) -> float:
        # Formula: baseSalary - (no_of_leaves * (baseSalary / 25))
        base_salary = self.employee.baseSalary
        daily_rate = base_salary / 25.0
        calculated = max(base_salary - (self.leave_count * daily_rate), 0.0)
        self.payable_salary = calculated
        return calculated



