from collections import Counter, defaultdict
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import MenuItem, Order, OrderItem, Table

TAX = Decimal("0.05")
SERVICE = Decimal("0.05")
FLOW = ["new", "preparing", "serving", "complete"]


def _money(value):
    return f"{value:,.2f}"


@login_required
def dashboard(request):
    orders = list(Order.objects.select_related("table").prefetch_related("items__item"))
    today = timezone.localdate()
    by_day = defaultdict(Decimal)
    for o in orders:
        by_day[timezone.localtime(o.created_at).date()] += o.total
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    values = [float(by_day.get(d, 0)) for d in days]
    top = max(values) or 1
    pts = " ".join(f"{i * 50},{round(100 - v / top * 90, 1)}" for i, v in enumerate(values))

    todays = [o for o in orders if timezone.localtime(o.created_at).date() == today]
    revenue = sum((o.total for o in todays), Decimal("0"))
    avg = revenue / len(todays) if todays else Decimal("0")

    sold, money, emoji = Counter(), defaultdict(Decimal), {}
    for o in orders:
        for i in o.items.all():
            sold[i.item.name] += i.qty
            money[i.item.name] += i.line_total
            emoji[i.item.name] = i.item.emoji
    top_items = [{"name": n, "qty": q, "emoji": emoji[n], "amount": _money(money[n])} for n, q in sold.most_common(4)]

    context = {
        "revenue": _money(revenue), "n_orders": len(todays), "avg": _money(avg),
        "guests": sum(o.guests for o in todays),
        "pts": pts, "day_labels": [d.strftime("%a") for d in days],
        "tables": Table.objects.all(), "top_items": top_items, "recent": orders[:6],
        "low_stock": MenuItem.objects.filter(stock__lte=5),
    }
    return render(request, "dashboard.html", context)


def _cart_lines(request):
    cart = request.session.get("cart", {})
    items = {str(i.pk): i for i in MenuItem.objects.filter(pk__in=[int(k) for k in cart])}
    lines, subtotal = [], Decimal("0")
    for key, qty in cart.items():
        item = items.get(key)
        if item:
            line = item.price * qty
            lines.append({"item": item, "qty": qty, "total": line})
            subtotal += line
    return lines, subtotal


@login_required
def order_new(request):
    cat = request.GET.get("cat", "")
    q = request.GET.get("q", "").strip()
    menu = MenuItem.objects.all()
    if cat:
        menu = menu.filter(category=cat)
    if q:
        menu = menu.filter(name__icontains=q)
    lines, subtotal = _cart_lines(request)
    tax, service = subtotal * TAX, subtotal * SERVICE
    context = {
        "menu": menu, "cats": [c[0] for c in MenuItem.CATEGORIES], "cat": cat, "lines": lines,
        "subtotal": _money(subtotal), "tax": _money(tax), "service": _money(service),
        "total": _money(subtotal + tax + service), "tables": Table.objects.filter(status="available"),
    }
    return render(request, "order_new.html", context)


@login_required
@require_POST
def cart_add(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    cart = request.session.get("cart", {})
    have = cart.get(str(pk), 0)
    if have + 1 > item.stock:
        messages.error(request, f"Only {item.stock} x {item.name} left in stock.")
    else:
        cart[str(pk)] = have + 1
    request.session["cart"] = cart
    return redirect("order_new")


@login_required
@require_POST
def cart_remove(request, pk):
    cart = request.session.get("cart", {})
    if str(pk) in cart:
        cart[str(pk)] -= 1
        if cart[str(pk)] <= 0:
            del cart[str(pk)]
    request.session["cart"] = cart
    return redirect("order_new")


@login_required
@require_POST
def place_order(request):
    lines, _ = _cart_lines(request)
    if not lines:
        messages.error(request, "Your cart is empty.")
        return redirect("order_new")
    table = Table.objects.filter(pk=request.POST.get("table") or 0, status="available").first()
    if table is None:
        messages.error(request, "Please choose an available table.")
        return redirect("order_new")
    for line in lines:
        if line["qty"] > line["item"].stock:
            messages.error(request, f"Not enough stock for {line['item'].name}.")
            return redirect("order_new")
    raw = request.POST.get("guests", "")
    guests = min(max(int(raw), 1), table.seats) if raw.isdigit() else 1
    with transaction.atomic():
        order = Order.objects.create(table=table, guests=guests)
        for line in lines:
            OrderItem.objects.create(order=order, item=line["item"], qty=line["qty"], price=line["item"].price)
            MenuItem.objects.filter(pk=line["item"].pk).update(stock=F("stock") - line["qty"])
        table.status = "occupied"
        table.save()
    request.session["cart"] = {}
    messages.success(request, f"Order #{order.pk} placed for {table}.")
    return redirect("orders")


@login_required
def orders(request):
    return render(request, "orders.html", {"orders": Order.objects.select_related("table").prefetch_related("items__item")})


@login_required
@require_POST
def order_advance(request, pk):
    order = get_object_or_404(Order, pk=pk)
    index = FLOW.index(order.status)
    if index < len(FLOW) - 1:
        order.status = FLOW[index + 1]
        order.save()
    if order.status == "complete":
        order.table.status = "available"
        order.table.save()
    return redirect("orders")


@login_required
def tables(request):
    return render(request, "tables.html", {"tables": Table.objects.all()})


@login_required
@require_POST
def table_set(request, pk):
    table = get_object_or_404(Table, pk=pk)
    status = request.POST.get("status")
    if status in ("available", "reserved") and table.status != "occupied":
        table.status = status
        table.save()
    return redirect("tables")


def api_menu(request):
    data = [{"id": m.id, "name": m.name, "category": m.category, "price": float(m.price), "stock": m.stock}
            for m in MenuItem.objects.all()]
    return JsonResponse({"menu": data})
