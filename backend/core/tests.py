from django.test import SimpleTestCase
from django.urls import reverse


class HealthCheckTests(SimpleTestCase):
    def test_health_check_returns_successful_json(self):
        response = self.client.get(reverse("health-check"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            { 
              "status": "ok", 
              "service": "Northstar-api"
            },
        )


    def test_health_check_rejects_post_requests(self):
        response = self.client.post(reverse("health-check"))
        self.assertEqual(response.status_code, 405)  # Method Not Allowed



