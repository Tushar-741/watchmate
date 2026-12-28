from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WatchListAV, WatchDetailAV, ReviewList, ReviewDetail,
    ReviewCreate, StreamPlatformVS, UserReview, WatchlistGV,
)

router = DefaultRouter()
router.register("stream", StreamPlatformVS, basename="streamplatform")

urlpatterns = [
    path("list/", WatchListAV.as_view(), name="movie-list"),
    path("<int:pk>/", WatchDetailAV.as_view(), name="movie-detail"),
    path("list2/", WatchlistGV.as_view(), name="watch-list"),
    path("", include(router.urls)),
    path("<int:pk>/review-create/", ReviewCreate.as_view(), name="review-create"),
    path("<int:pk>/reviews/", ReviewList.as_view(), name="review_list"),
    path("review/<int:pk>/", ReviewDetail.as_view(), name="review-detail"),
    path("reviews/", UserReview.as_view(), name="user-review-detail"),
]
