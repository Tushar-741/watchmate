from django.db import transaction
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle

from watchlist_app.models import Review, StreamPlatform, Watchlist
from .pagination import WatchListLOPaginaation
from .permissions import IsAdminOrReadOnly, IsReviewUserOrReadOnly
from .serializers import ReviewSerializer, StreamPlatformSerializer, WatchListSerializer
from .throttling import ReviewCreateThrottle, ReviewListThrottle


def refresh_rating(watchlist):
    ratings = Review.objects.filter(watchlist=watchlist).aggregate(
        average=Avg("rating"), count=Count("pk")
    )
    watchlist.avg_rating = ratings["average"] or 0
    watchlist.number_rating = ratings["count"]
    watchlist.save(update_fields=["avg_rating", "number_rating"])


class UserReview(generics.ListAPIView):
    serializer_class = ReviewSerializer

    def get_queryset(self):
        username = self.request.query_params.get("username")
        return Review.objects.filter(review_user__username=username).order_by("pk")


class ReviewCreate(generics.CreateAPIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ReviewCreateThrottle]
    serializer_class = ReviewSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        watchlist = get_object_or_404(Watchlist.objects.select_for_update(), pk=self.kwargs["pk"])
        if Review.objects.filter(watchlist=watchlist, review_user=self.request.user).exists():
            raise ValidationError("You have already reviewed this movie.")
        serializer.save(watchlist=watchlist, review_user=self.request.user)
        refresh_rating(watchlist)


class ReviewList(generics.ListAPIView):
    serializer_class = ReviewSerializer
    throttle_classes = [ReviewListThrottle]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["review_user__username", "active"]

    def get_queryset(self):
        return Review.objects.filter(watchlist=self.kwargs["pk"]).order_by("pk")


class ReviewDetail(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsReviewUserOrReadOnly]
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "review-detail"

    @transaction.atomic
    def perform_update(self, serializer):
        watchlist = Watchlist.objects.select_for_update().get(pk=serializer.instance.watchlist_id)
        serializer.save()
        refresh_rating(watchlist)

    @transaction.atomic
    def perform_destroy(self, instance):
        watchlist = Watchlist.objects.select_for_update().get(pk=instance.watchlist_id)
        instance.delete()
        refresh_rating(watchlist)


class StreamPlatformVS(viewsets.ModelViewSet):
    permission_classes = [IsAdminOrReadOnly]
    queryset = StreamPlatform.objects.all().order_by("pk")
    serializer_class = StreamPlatformSerializer


class WatchlistGV(generics.ListCreateAPIView):
    permission_classes = [IsAdminOrReadOnly]
    queryset = Watchlist.objects.select_related("platform").all().order_by("pk")
    serializer_class = WatchListSerializer
    pagination_class = WatchListLOPaginaation
    filter_backends = [filters.SearchFilter, filters.OrderingFilter, DjangoFilterBackend]
    search_fields = ["title", "platform__name"]
    ordering_fields = ["avg_rating", "title", "created"]
    filterset_fields = ["active", "platform"]


class WatchListAV(generics.ListCreateAPIView):
    permission_classes = [IsAdminOrReadOnly]
    queryset = Watchlist.objects.select_related("platform").all().order_by("pk")
    serializer_class = WatchListSerializer


class WatchDetailAV(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminOrReadOnly]
    queryset = Watchlist.objects.select_related("platform").all()
    serializer_class = WatchListSerializer
