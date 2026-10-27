from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def health_check(request):
    """
    Health check endpoint to verify that the application is running.
    """
    return JsonResponse(
        {
            "status": "ok",
            "service": "Northstar-api",
        }
    ) 
