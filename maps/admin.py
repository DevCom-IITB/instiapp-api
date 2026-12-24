from django.contrib import admin
from django.db.models import Count, IntegerField, OuterRef, Subquery

from maps.models import Place, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "icon")
    search_fields = ("name",)


@admin.register(Place)
class PlaceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "osm_type",
        "osm_id",
        "parent_place",
        "floor",
        "is_published",
        "shared_places_count",
    )
    list_filter = ("tags", "is_published", "parent_place", "osm_type")
    search_fields = ("name", "aliases")
    filter_horizontal = ("tags",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        shared_qs = (
            Place.objects.filter(
                osm_type=OuterRef("osm_type"),
                osm_id=OuterRef("osm_id"),
            )
            .order_by()
            .values("osm_type", "osm_id")
            .annotate(cnt=Count("id"))
            .values("cnt")
        )
        return (
            qs.select_related("parent_place")
            .prefetch_related("tags")
            .annotate(
                shared_feature_count=Subquery(
                    shared_qs, output_field=IntegerField()
                )
            )
        )

    def shared_places_count(self, obj):
        return obj.shared_feature_count

    shared_places_count.short_description = "Places on OSM ref"
    shared_places_count.admin_order_field = "shared_feature_count"