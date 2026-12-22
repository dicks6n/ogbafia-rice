from django.contrib.auth import views as auth
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("rice/", views.shop, name="shop"),
    path("rice/<slug:slug>/", views.rice, name="rice"),
    path("varieties/", views.varieties, name="varieties"),
    path("for/<slug:slug>/", views.channel, name="channel"),
    path("order-sheet/", views.order_sheet, name="order_sheet"),
    path("cart/", views.cart_view, name="cart"),
    path("cart/add/", views.cart_add, name="cart_add"),
    path("cart/update/", views.cart_update, name="cart_update"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/<str:reference>/", views.order_view, name="order"),
    path("orders/<str:reference>/again/", views.reorder, name="reorder"),
    path("track/", views.track, name="track"),
    path("quote/", views.quote, name="quote"),
    path("quote/sent/", views.quote_sent, name="quote_sent"),
    path("board/", views.board, name="board"),
    path("board/new/", views.board_new, name="board_new"),
    path("board/<int:pk>/", views.trade_post, name="trade_post"),
    path("account/", views.account, name="account"),
    path("account/details/", views.profile, name="profile"),
    path("register/", views.register, name="register"),
    path("login/", auth.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
]
