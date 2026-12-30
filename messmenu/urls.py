"""URLs for mess menu."""
from django.urls import path
from messmenu.views import get_mess, get_menu_last_updated, getUserMess, getRnoQR

urlpatterns = [
    path("mess", get_mess),
    path("menu-last-updated/<str:hostel>", get_menu_last_updated),
    path("getUserMess", getUserMess),
    path("getEncr", getRnoQR),
]
