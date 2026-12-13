import uuid

from django.db import models

"""
A saved conversation with the agent, so follow-up questions work
("what if the bonus is CHF 40,000?") and a chat can be picked up again later.
"""


class Conversation(models.Model):
    id = models.UUIDField(primary_key = True, default = uuid.uuid4, editable = False)
    created_at = models.DateTimeField(auto_now_add = True)
    updated_at = models.DateTimeField(auto_now = True)

    # every message of the conversation, as PydanticAI's JSON: the user's
    # questions, the model's replies and thinking, and every tool call and result
    messages_json = models.TextField(default = "[]")

    # how many questions the user has asked, kept so the limit can be
    # checked without reading the whole history
    turns = models.PositiveIntegerField(default = 0)

    def __str__(self):
        return f"Conversation {self.id} ({self.turns} questions)"
