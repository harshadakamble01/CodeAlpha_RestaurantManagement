from decimal import Decimal

from django.db import models
from django.utils import timezone


class MenuItem(models.Model):
    CATEGORIES = [("Starters", "Starters"), ("Main Course", "Main Course"), ("Beverages", "Beverages"), ("Desserts", "Desserts")]

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORIES)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    stock = models.PositiveIntegerField(default=20)
    emoji = models.CharField(max_length=8, default="\U0001F37D")

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return self.name

    @property
    def low_stock(self):
        return self.stock <= 5


class Table(models.Model):
    STATUS = [("available", "Available"), ("occupied", "Occupied"), ("reserved", "Reserved")]

    number = models.PositiveIntegerField(unique=True)
    seats = models.PositiveIntegerField(default=4)
    status = models.CharField(max_length=10, choices=STATUS, default="available")

    class Meta:
        ordering = ["number"]

    def __str__(self):
        return f"Table {self.number}"


class Order(models.Model):
    STATUS = [("new", "New"), ("preparing", "Preparing"), ("serving", "Serving"), ("complete", "Complete")]
    PILLS = {"new": "info", "preparing": "warn", "serving": "orange", "complete": "ok"}

    table = models.ForeignKey(Table, on_delete=models.CASCADE, related_name="orders")
    guests = models.PositiveIntegerField(default=2)
    status = models.CharField(max_length=10, choices=STATUS, default="new")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk}"

    @property
    def total(self):
        return sum((i.line_total for i in self.items.all()), Decimal("0"))

    @property
    def pill(self):
        return self.PILLS.get(self.status, "info")

    @property
    def summary(self):
        items = list(self.items.all())
        if not items:
            return "-"
        first = f"{items[0].item.name} x{items[0].qty}"
        return first if len(items) == 1 else f"{first} +{len(items) - 1} more"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    qty = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=8, decimal_places=2)

    @property
    def line_total(self):
        return self.qty * self.price
