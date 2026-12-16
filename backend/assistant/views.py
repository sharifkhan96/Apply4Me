from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from . import brain, llm


class AssistantThrottle(UserRateThrottle):
    rate = "60/min"


@api_view(["GET"])
def conversation(request):
    convo = brain.conversation_for(request.user)
    return Response({"messages": convo.messages[-100:], "interviewing": convo.interviewing, "llm": llm.status()})


@api_view(["POST"])
@throttle_classes([AssistantThrottle])
def chat(request):
    text = (request.data.get("message") or "").strip()
    if not text:
        return Response({"detail": "Say something first."}, status=400)
    return Response({"messages": brain.handle(request.user, text),
                     "interviewing": brain.conversation_for(request.user).interviewing})


@api_view(["POST"])
def reset(request):
    convo = brain.conversation_for(request.user)
    convo.messages, convo.pending_field, convo.interviewing, convo.skipped = [], "", False, []
    convo.save()
    return Response({"messages": []})


@api_view(["POST"])
@throttle_classes([AssistantThrottle])
def draft(request):
    question = (request.data.get("question") or "").strip()
    if not question:
        return Response({"detail": "Which question?"}, status=400)
    try:
        text = brain.draft_answer(request.user, question[:500], (request.data.get("event_title") or "")[:200],
                                  max(30, min(int(request.data.get("max_words") or 120), 300)))
    except llm.LLMUnavailable as exc:
        return Response({"detail": str(exc)}, status=503)
    return Response({"draft": text})


@api_view(["GET"])
def status(request):
    return Response(llm.status())
