# CodeAlpha_RestaurantManagement

Restaurant Management System (CodeAlpha Backend Development internship, Task 3). Django + SQLite.

## Features
- Dashboard: today's revenue, orders, avg ticket, guests, sales chart, table status, top items, recent orders, stock alerts
- Menu with categories, cart, order placing with table availability check
- Inventory auto-updates when an order is placed (stock alerts when low)
- Order tracking: New -> Preparing -> Serving -> Complete (table is freed automatically)
- Table reservations, admin panel, JSON API `/api/menu/`

## Run
```bash
pip install -r requirements.txt
python manage.py makemigrations restaurant
python manage.py migrate
python manage.py seed          # demo data + staff login admin / admin12345
python manage.py runserver
```
Open http://127.0.0.1:8000 and log in.
