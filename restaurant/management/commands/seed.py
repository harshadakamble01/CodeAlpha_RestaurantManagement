import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from restaurant.models import MenuItem, Order, OrderItem, Table

MENU = [
    ("Supreme Pizza", "Main Course", 350, "\U0001F355"), ("Tagliatelle Molto", "Main Course", 420, "\U0001F35D"),
    ("Penne Funghi Chicken", "Main Course", 390, "\U0001F35C"), ("Grilled Salmon", "Main Course", 650, "\U0001F41F"),
    ("Mushroom Burger", "Main Course", 260, "\U0001F354"), ("Double Beef Burger", "Main Course", 320, "\U0001F969"),
    ("Garlic Bread", "Starters", 150, "\U0001F956"), ("Crispy Corn", "Starters", 180, "\U0001F33D"),
    ("Fresh Salad", "Starters", 170, "\U0001F957"), ("Boba Tea", "Beverages", 140, "\U0001F9CB"),
    ("Iced Coffee", "Beverages", 120, "\u2615"), ("Lemonade", "Beverages", 90, "\U0001F34B"),
    ("Macarons", "Desserts", 220, "\U0001F36A"), ("Chocolate Lava Cake", "Desserts", 240, "\U0001F370"),
]
SEATS = [2, 4, 4, 6, 2, 4, 6, 4, 2, 4]
STATE = {1: "occupied", 3: "reserved", 4: "occupied", 6: "reserved", 8: "occupied"}


class Command(BaseCommand):
    help = "Load demo menu, tables and orders"

    def handle(self, *args, **options):
        if MenuItem.objects.exists():
            self.stdout.write("Demo data already exists.")
            return
        rng = random.Random(3)
        now = timezone.now()
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin12345")
        items = [MenuItem.objects.create(name=n, category=c, price=p, emoji=e, stock=rng.choice([3, 4, 12, 18, 25, 30]))
                 for n, c, p, e in MENU]
        tables = [Table.objects.create(number=i + 1, seats=s, status=STATE.get(i + 1, "available"))
                  for i, s in enumerate(SEATS)]
        for day in range(7):
            for _ in range(8 if day == 0 else rng.randint(5, 9)):
                table = rng.choice(tables)
                status = rng.choice(["new", "preparing", "serving", "complete"]) if day == 0 else "complete"
                order = Order.objects.create(
                    table=table, guests=rng.randint(1, table.seats), status=status,
                    created_at=now - timedelta(days=day, minutes=rng.randint(5, 540)))
                for item in rng.sample(items, rng.randint(1, 3)):
                    OrderItem.objects.create(order=order, item=item, qty=rng.randint(1, 3), price=item.price)
        self.stdout.write("Demo data loaded. Staff login: admin / admin12345")
