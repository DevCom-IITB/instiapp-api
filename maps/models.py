from django.db import models
from urllib.parse import urlparse

from django.conf import settings
from django.core.exceptions import ValidationError


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    icon = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return self.name


class Place(models.Model):
    class OSMType(models.TextChoices):
        NODE = "node", "Node"
        WAY = "way", "Way"
        RELATION = "relation", "Relation"

    name = models.CharField(max_length=200)
    aliases = models.JSONField(default=list, blank=True)
    description = models.TextField(blank=True)

    osm_type = models.CharField(
        max_length=10,
        choices=OSMType.choices,
    )
    osm_id = models.PositiveBigIntegerField()

    parent_place = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="child_places",
    )
    floor = models.CharField(max_length=50, blank=True)
    tags = models.ManyToManyField(Tag, blank=True)
    photo_urls = models.JSONField(default=list, blank=True)
    is_published = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=["osm_type", "osm_id"]),
        ]


    def clean(self):
        super().clean()
        errors = {}

        # 1. Validate osm_type and osm_id (> 0)
        if self.osm_type not in self.OSMType.values:
            errors["osm_type"] = "Unsupported OSM element type."
        if self.osm_id is not None and self.osm_id <= 0:
            errors["osm_id"] = "OSM ID must be a positive integer."

        # 2. Validate aliases as a list of strings
        if not isinstance(self.aliases, list) or not all(
            isinstance(item, str) for item in self.aliases
        ):
            errors["aliases"] = "Aliases must be a list of strings."

        # 3. Validate photo_urls against the configured MEDIA_URL (.jpg uploads)
        media_parsed = urlparse(settings.MEDIA_URL)
        if not isinstance(self.photo_urls, list):
            errors["photo_urls"] = "Photo URLs must be a list of image URLs."
        else:
            for item in self.photo_urls:
                if not isinstance(item, str):
                    errors["photo_urls"] = "Each photo URL must be a string."
                    break
                parsed = urlparse(item)
                if (
                    parsed.scheme not in ("http", "https")
                    or parsed.netloc != media_parsed.netloc
                    or not parsed.path.startswith(media_parsed.path)
                    or ".." in parsed.path.split("/")
                    or not parsed.path.lower().endswith(".jpg")
                ):
                    errors["photo_urls"] = (
                        f"Invalid photo URL: {item}. Use an uploaded .jpg URL under {settings.MEDIA_URL}."
                    )
                    break

        # 4. Validate parent_place (no self-reference/cycles, matching OSM ref, published parent)
        if self.parent_place is not None:
            if self.pk and self.parent_place_id == self.pk:
                errors["parent_place"] = "A place cannot be its own parent."
            else:
                seen = {self.pk} if self.pk else set()
                ancestor = self.parent_place
                while ancestor is not None:
                    if ancestor.pk in seen:
                        errors["parent_place"] = (
                            "Parent relationship cannot create a cycle."
                        )
                        break
                    seen.add(ancestor.pk)
                    ancestor = ancestor.parent_place

            if (
                self.osm_type
                and self.osm_id
                and (
                    self.parent_place.osm_type != self.osm_type
                    or self.parent_place.osm_id != self.osm_id
                )
            ):
                errors["osm_id"] = (
                    "A child place must match its parent place's osm_type and osm_id."
                )

            if self.is_published and not self.parent_place.is_published:
                errors["parent_place"] = (
                    "A published child place must have a published parent place."
                )

        # 5. Protect existing published/linked children when editing a parent
        if self.pk:
            if not self.is_published and self.child_places.filter(is_published=True).exists():
                errors["is_published"] = (
                    "Cannot unpublish a place while it has published child places."
                )
            if (
                self.osm_type
                and self.osm_id
                and self.child_places.exclude(
                    osm_type=self.osm_type, osm_id=self.osm_id
                ).exists()
            ):
                errors["osm_id"] = (
                    "Update or detach child places before changing this parent's OSM reference."
                )

        if errors:
            raise ValidationError(errors)
