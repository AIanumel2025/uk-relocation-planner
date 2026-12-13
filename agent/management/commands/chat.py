"""
Chat with the agent in the terminal:

    python3 manage.py chat                     starts a new conversation
    python3 manage.py chat --resume <id>       continues a saved one

Every question costs API credits. Type "quit" (or press Ctrl+C) to stop.
"""

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand

from agent.conversations import ConversationFull, MAX_TURNS, chat
from agent.models import Conversation


class Command(BaseCommand):
    help = "Chat with the relocation agent in the terminal (uses API credits)."

    def add_arguments(self, parser):
        parser.add_argument("--resume", help = "id of a saved conversation to continue")

    def handle(self, *args, **options):
        conversation_id = options["resume"]
        if conversation_id:
            try:
                saved = Conversation.objects.get(id = conversation_id)
            except (Conversation.DoesNotExist, ValidationError):
                self.stderr.write(f"No saved conversation with id {conversation_id}")
                return
            self.stdout.write(f"Continuing conversation {saved.id} ({saved.turns}/{MAX_TURNS} questions)")
        else:
            self.stdout.write(f"New conversation. Up to {MAX_TURNS} questions; type quit to stop.")

        while True:
            try:
                question = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if question.lower() in ("quit", "exit"):
                break
            if not question:
                continue

            try:
                conversation, plan = chat(question, conversation_id)
            except ConversationFull as exc:
                self.stdout.write(str(exc))
                break

            conversation_id = conversation.id
            self.stdout.write(f"\nAgent ({plan['status']}):\n{plan['answer']}")
            if plan["combined_employer_cost"]:
                self.stdout.write(f"\nCombined employer cost: £{plan['combined_employer_cost']['total']}")

        if conversation_id:
            self.stdout.write(f"\nSaved. To continue later: python3 manage.py chat --resume {conversation_id}")
