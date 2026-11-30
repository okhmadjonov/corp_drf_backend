from rest_framework import serializers

from apps.categories.models import Gender, Season, Tag


class NameInSerializer(serializers.Serializer):
    # CharField bosh/oxiridagi bo'shliqlarni o'zi kesadi (" Yozgi " -> "Yozgi")
    name = serializers.CharField(min_length=1, max_length=50)


class GenderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Gender
        fields = ["id", "name"]


class SeasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Season
        fields = ["id", "name"]


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]
