from django.urls import path

from maps.views import PlaceViewSet

urlpatterns = [
    path(
        "places/",
        PlaceViewSet.as_view({"get": "list"}),
        name="maps-places",
    ),
]