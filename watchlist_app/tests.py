from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.authtoken.models import Token
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Review, StreamPlatform, Watchlist

User = get_user_model()


class WatchMateTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_user(username="admin-user", password="unique-password", is_staff=True)
        self.member = User.objects.create_user(username="reviewer1", password="unique-password")
        self.other = User.objects.create_user(username="reviewer2", password="unique-password")
        self.platform = StreamPlatform.objects.create(name="Example", about="Example service", website="https://example.com")
        self.movie = Watchlist.objects.create(title="The Project", storyline="A backend demo", platform=self.platform)

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get(user=user).key}")

    def test_public_reads_and_admin_only_write(self):
        self.assertEqual(self.client.get("/watch/list/").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/watch/stream/").status_code, status.HTTP_200_OK)
        body = {"title": "Another Title", "storyline": "Demo", "active": True, "platform_id": self.platform.pk}
        self.assertEqual(self.client.post("/watch/list/", body).status_code, status.HTTP_401_UNAUTHORIZED)
        self.authenticate(self.member)
        for url in ("/watch/list/", "/watch/list2/"):
            self.assertEqual(self.client.post(url, body).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(f"/watch/{self.movie.pk}/").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post("/watch/stream/", {"name":"New","about":"Demo","website":"https://example.com"}).status_code, status.HTTP_403_FORBIDDEN)
        self.authenticate(self.admin)
        created = self.client.post("/watch/list/", body)
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        self.assertEqual(created.data["platform"], self.platform.name)
        movie_id = created.data["id"]
        self.assertEqual(self.client.patch(f"/watch/{movie_id}/", {"title": "Updated"}).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(f"/watch/{movie_id}/").status_code, status.HTTP_204_NO_CONTENT)

    def test_review_creation_validation_and_owner_permissions(self):
        url = f"/watch/{self.movie.pk}/review-create/"
        self.assertEqual(self.client.post(url, {"rating": 5}).status_code, status.HTTP_401_UNAUTHORIZED)
        self.authenticate(self.member)
        self.assertEqual(self.client.post(url, {"rating": 6}).status_code, status.HTTP_400_BAD_REQUEST)
        created = self.client.post(url, {"rating": 5, "description": "Great"})
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        cache.clear()
        self.assertEqual(self.client.post(url, {"rating": 4}).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.post(f"/watch/{self.movie.pk}/reviews/", {"rating": 3}).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.post("/watch/reviews/", {"rating": 3}).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.post("/watch/999999/review-create/", {"rating": 3}).status_code, status.HTTP_404_NOT_FOUND)
        review_url = f"/watch/review/{created.data['id']}/"
        self.authenticate(self.other)
        self.assertEqual(self.client.patch(review_url, {"rating": 2}).status_code, status.HTTP_403_FORBIDDEN)
        self.authenticate(self.member)
        self.assertEqual(self.client.patch(review_url, {"rating": 4}).status_code, status.HTTP_200_OK)
        self.movie.refresh_from_db()
        self.assertEqual(self.movie.avg_rating, 4)
        self.assertEqual(self.client.delete(review_url).status_code, status.HTTP_204_NO_CONTENT)
        self.movie.refresh_from_db()
        self.assertEqual(self.movie.number_rating, 0)
        self.assertEqual(self.movie.avg_rating, 0)

    def test_rating_is_true_average_of_three(self):
        third = User.objects.create_user(username="reviewer3", password="unique-password")
        for user, rating in ((self.member, 1), (self.other, 4), (third, 4)):
            self.authenticate(user)
            self.assertEqual(self.client.post(f"/watch/{self.movie.pk}/review-create/", {"rating": rating}).status_code,
                             status.HTTP_201_CREATED)
        self.movie.refresh_from_db()
        self.assertEqual(self.movie.number_rating, 3)
        self.assertAlmostEqual(self.movie.avg_rating, 3)

    def test_search_filter_pagination_ordering(self):
        Watchlist.objects.create(title="Other movie", storyline="Second", platform=self.platform, active=False)
        response = self.client.get("/watch/list2/?search=project&active=true&limit=1&start=0&ordering=-avg_rating")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], self.movie.title)
