"""
Conversation memory for the agent.

Each question is answered with the whole conversation so far, so the agent
remembers the inputs and results of earlier questions. The history is never
trimmed or edited: Claude Opus 5.5 ties its thinking to the exact conversation
that produced it, and prompt caching only works while the start of the
conversation stays the same. Instead, a conversation is capped at MAX_TURNS
questions, and the user is asked to start a new one after that.
"""

from django.core.exceptions import ValidationError
from pydantic_ai.messages import ModelMessagesTypeAdapter

from .core import ask
from .models import Conversation
from .output import build_plan

# about 20 questions is plenty for one assignment plan, and keeps the cost of
# each new question (which resends the whole history) under control
MAX_TURNS = 20


class ConversationFull(Exception):
    pass


def load_history(conversation):
    return ModelMessagesTypeAdapter.validate_json(conversation.messages_json)


def chat(question, conversation_id = None):
    """
    Answers one question. Pass conversation_id to continue a conversation, or
    leave it out to start a new one. Returns (conversation, plan), where plan
    is what build_plan() returns. Raises Conversation.DoesNotExist for an
    unknown or malformed id, and ConversationFull after MAX_TURNS questions.
    """
    if conversation_id is None:
        conversation = Conversation()
        history = []
    else:
        try:
            conversation = Conversation.objects.get(id = conversation_id)
        except ValidationError: # not a valid id at all: treat it as unknown
            raise Conversation.DoesNotExist(f"No conversation with id {conversation_id}")
        history = load_history(conversation)

    if conversation.turns >= MAX_TURNS:
        raise ConversationFull(
            f"This conversation has reached {MAX_TURNS} questions. "
            "Please start a new one."
            )

    result = ask(question, message_history = history)

    # all_messages() is the earlier history plus this question's messages
    conversation.messages_json = result.all_messages_json().decode()
    conversation.turns += 1
    conversation.save()

    return conversation, build_plan(result)
