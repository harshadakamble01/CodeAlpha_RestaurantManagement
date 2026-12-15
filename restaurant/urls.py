from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("tables/", views.tables, name="tables"),
    path("tables/<int:pk>/set/", views.table_set, name="table_set"),
    path("order/new/", views.order_new, name="order_new"),
    path("cart/add/<int:pk>/", views.cart_add, name="cart_add"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("order/place/", views.place_order, name="place_order"),
    path("orders/", views.orders, name="orders"),
    path("orders/<int:pk>/advance/", views.order_advance, name="order_advance"),
    path("api/menu/", views.api_menu, name="api_menu"),
]
