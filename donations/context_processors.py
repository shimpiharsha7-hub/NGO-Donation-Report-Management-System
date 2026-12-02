from django.conf import settings


def ngo_info(request):
    """Makes the NGO's name/address/email available in every template."""
    return {
        "NGO_NAME": settings.NGO_NAME,
        "NGO_ADDRESS": settings.NGO_ADDRESS,
        "NGO_EMAIL": settings.NGO_EMAIL,
    }
