from rest_framework import serializers
from watchlist_app.models import Review, StreamPlatform, Watchlist


class ReviewSerializer(serializers.ModelSerializer):
    review_user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Review
        exclude = ("watchlist",)


class WatchListSerializer(serializers.ModelSerializer):
    # Keep the original platform-name response while accepting a real foreign key.
    platform = serializers.CharField(source="platform.name", read_only=True)
    platform_id = serializers.PrimaryKeyRelatedField(
        source="platform", queryset=StreamPlatform.objects.all(), write_only=True
    )

    class Meta:
        model = Watchlist
        fields = "__all__"
        read_only_fields = ("avg_rating", "number_rating")


class StreamPlatformSerializer(serializers.ModelSerializer):
    watchlist = WatchListSerializer(many=True, read_only=True)

    class Meta:
        model = StreamPlatform
        fields = "__all__"
