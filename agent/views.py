import json
import logging

from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from pydantic_ai.exceptions import (
    ModelAPIError,
    ModelAuthenticationError,
    ModelQuotaExceededError,
    ModelRateLimitError,
    UnexpectedModelBehavior,
    UsageLimitExceeded,
)

from calculator.views import error_response

from .claude_client import provider
from .conversations import ConversationFull, chat, load_history, max_turns
from .models import Conversation
from .output import latest_plan, transcript

"""
The HTTP layer for the agent. Like the cost and immigration views, it reads
the inputs, checks them, calls the agent and returns JSON. Every failure comes
back as {"error": "..."} with a readable message, never a crash page.

POST /api/agent/chat/                      ask a question
GET  /api/agent/conversations/<id>/        reload a saved conversation
"""

logger = logging.getLogger(__name__)

max_message_length = 4000 # characters; a question is a few sentences


def model_error_response(exc):
    # turns a failed call to the Claude API into a message the user can act on.
    # The most specific errors come first: several are subclasses of the later ones.
    on_aws = provider() in ("bedrock", "aws")
    if isinstance(exc, ModelQuotaExceededError):
        account = "AWS account" if on_aws else "Claude API account"
        return error_response(f"The {account} has run out of credits for Claude.", status = 503)
    if isinstance(exc, ModelAuthenticationError):
        if on_aws:
            return error_response(
                "AWS did not accept the server's credentials for Claude. Check the AWS keys "
                "and region in the server's .env, then restart the server.", status = 503)
        return error_response(
            "The server is not signed in to the Claude API. Run `ant auth login` "
            "or set ANTHROPIC_API_KEY, then restart the server.", status = 503)
    if isinstance(exc, ModelRateLimitError):
        return error_response("Too many requests to the Claude API. Please wait a minute and try again.", status = 429)
    if isinstance(exc, UsageLimitExceeded):
        return error_response("The agent took too many steps on this question. Please try rephrasing it.", status = 502)
    if isinstance(exc, ModelAPIError):
        return error_response("The Claude API could not answer just now. Please try again.", status = 502)
    # UnexpectedModelBehavior: for example the answer still failed the amount
    # check after the model's retries
    return error_response("The agent could not produce a checked answer. Please try again.", status = 502)


@csrf_exempt # a JSON API called by the frontend, with no login or session cookie to protect
@require_POST
def agent_chat(request):
    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return error_response("the request body must be JSON")
    if not isinstance(body, dict):
        return error_response("the request body must be a JSON object")

    message = body.get("message")
    if not isinstance(message, str) or message.strip() == "":
        return error_response("message is required")
    message = message.strip()
    if len(message) > max_message_length:
        return error_response(f"message must be at most {max_message_length} characters")

    conversation_id = body.get("conversation_id")
    if conversation_id is not None and not isinstance(conversation_id, str):
        return error_response("conversation_id must be a string")

    try:
        conversation, plan = chat(message, conversation_id)
    except Conversation.DoesNotExist:
        return error_response("conversation not found", status = 404)
    except ConversationFull as exc:
        return error_response(str(exc), status = 409)
    except (ModelAPIError, UsageLimitExceeded, UnexpectedModelBehavior) as exc:
        # the details go to the server log; the user gets a readable message.
        # Nothing was saved, so the question can simply be asked again.
        logger.exception("agent run failed")
        return model_error_response(exc)

    response = {
        "conversation_id": conversation.id,
        "turns": conversation.turns,
        "max_turns": max_turns,
        **plan,
        }
    return JsonResponse(response, status = 200, encoder = DjangoJSONEncoder)


@require_GET
def agent_conversation(request, conversation_id):
    try:
        conversation = Conversation.objects.get(id = conversation_id)
    except (Conversation.DoesNotExist, ValidationError):
        return error_response("conversation not found", status = 404)

    messages = load_history(conversation)
    response = {
        "conversation_id": conversation.id,
        "turns": conversation.turns,
        "max_turns": max_turns,
        "messages": transcript(messages),
        "plan": latest_plan(messages),
        }
    return JsonResponse(response, status = 200, encoder = DjangoJSONEncoder)
