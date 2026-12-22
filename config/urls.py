from django.contrib import admin
from django.urls import include, path

admin.site.site_header = admin.site.site_title = "Rice shop office"
admin.site.index_title = "Orders, stock, prices and enquiries"

urlpatterns = [
    path("office/", admin.site.urls),
    path("", include("shop.urls")),
]
