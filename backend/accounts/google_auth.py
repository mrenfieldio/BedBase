from django.conf import settings
from google.oauth2 import id_token
from google.auth.transport import requests


def verify_google_token(credential):

    if not settings.GOOGLE_CLIENT_ID:
        raise ValueError("Google Client ID is not configured.")

    idinfo = id_token.verify_oauth2_token(
        credential,
        requests.Request(),
        settings.GOOGLE_CLIENT_ID
    )

    email = idinfo.get("email")
    email_verified = idinfo.get("email_verified", False)
    google_id = idinfo.get("sub")

    if not email or not email_verified or not google_id:
        raise ValueError("Google account email is not verified.")

    return {
        "google_id": google_id,
        "email": email.strip().lower(),
        "full_name": idinfo.get("name", ""),
    }
