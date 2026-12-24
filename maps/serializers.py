from rest_framework import serializers

from maps.models import Place, Tag


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ("id", "name", "icon")
        read_only_fields = ("id", "name", "icon")


class PlaceSerializer(serializers.ModelSerializer):
    osm_id = serializers.CharField(read_only=True)
    parent_place_id = serializers.IntegerField(read_only=True, allow_null=True)
    tag_ids = serializers.SerializerMethodField()
    aliases = serializers.SerializerMethodField()
    photo_urls = serializers.SerializerMethodField()

    class Meta:
        model = Place
        fields = (
            "id",
            "name",
            "aliases",
            "description",
            "osm_type",
            "osm_id",
            "parent_place_id",
            "floor",
            "tag_ids",
            "photo_urls",
        )
        read_only_fields = ("id", "name", "description", "osm_type", "floor")

    def get_tag_ids(self, obj):
        return [tag.id for tag in obj.tags.all()]

    def get_aliases(self, obj):
        return obj.aliases if isinstance(obj.aliases, list) else []

    def get_photo_urls(self, obj):
        return obj.photo_urls if isinstance(obj.photo_urls, list) else []