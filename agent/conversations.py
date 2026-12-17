"""
The conversation memory for the agent.

Each question is answered with the whole conversation so far, so the agent
remembers the inputs and results of earlier questions. The history is never
trimmed or edited: Claude Opus 5.5 ties its thinking to the exact conversation
that produced it, and prompt caching only works while the start of the
conversation stays the same. Instead, a conversation is capped at max_turns
questions, and the user is asked to start a new one after that.
"""

from django.core.exceptions import ValidationError
from pydantic_ai.messages import ModelMessagesTypeAdapter, ModelResponse

from .core import ask
from .models import Conversation
from .output import build_plan
from .usage import usage_of_run

# about 20 questions keeps the cost of each new question  under control
max_turns = 20


class ConversationFull(Exception):
    pass


def load_history(conversation):
    return ModelMessagesTypeAdapter.validate_json(conversation.messages_json)


def chat(question, conversation_id = None, on_usage = None):
    """
    Answers one question. Pass conversation_id to continue a conversation, or
    leave it out to start a new one. Returns (conversation, plan), where plan
    is what build_plan() returns. Raises Conversation.DoesNotExist for an
    unknown or malformed id, and ConversationFull after max_turns questions.

    on_usage, if given, is called as on_usage(model_name, usage) with the tokens
    this question used, so the caller can work out its cost (see usage.py).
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

    if conversation.turns >= max_turns:
        raise ConversationFull(
            f"This conversation has reached {max_turns} questions. "
            "Please start a new one."
            )

    result = ask(question, message_history = history)

    if on_usage is not None:
        responses = [m for m in result.new_messages() if isinstance(m, ModelResponse)]
        model_name = responses[-1].model_name if responses else None
        on_usage(model_name, usage_of_run(result.usage()))

    # all_messages() is the earlier history plus this question's messages
    conversation.messages_json = result.all_messages_json().decode()
    conversation.turns += 1
    conversation.save()

    return conversation, build_plan(result)
