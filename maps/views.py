from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from maps.models import Place, Tag
from maps.serializers import PlaceSerializer, TagSerializer


class PlaceViewSet(ViewSet):
    permission_classes = [AllowAny]
    authentication_classes = []

    def list(self, request):
        places = (
            Place.objects.filter(is_published=True)
            .prefetch_related("tags")
            .order_by("id")
        )
        tags = (
            Tag.objects.filter(place__is_published=True)
            .distinct()
            .order_by("id")
        )

        response = Response(
            {
                "tags": TagSerializer(tags, many=True).data,
                "places": PlaceSerializer(places, many=True).data,
            }
        )
        response["Cache-Control"] = "public, max-age=300"
        return response