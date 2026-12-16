"""CORS for the autofill bookmarklet, which runs on any event site.

Only /api/autofill/ is opened to every origin. It is authenticated by a separate,
revocable autofill key, never by the login token.
"""
from django.http import HttpResponse

AUTOFILL_PREFIX = "/api/autofill/"


class PrivateNetworkAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith(AUTOFILL_PREFIX):
            return self.get_response(request)
        if request.method == "OPTIONS":
            response = HttpResponse(status=204)
        else:
            response = self.get_response(request)
        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, X-Autofill-Key"
        response["Access-Control-Max-Age"] = "600"
        # Chrome's Private Network Access: lets a public https page call this local server.
        response["Access-Control-Allow-Private-Network"] = "true"
        return response
