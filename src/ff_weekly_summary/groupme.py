"""GroupMe bot message delivery adapter."""

import requests


class GroupMeClient:
    POST_URL = "https://api.groupme.com/v3/bots/post"
    MAX_MESSAGE_LENGTH = 1000

    def __init__(self, bot_id: str | None, timeout: float = 20) -> None:
        self.bot_id = bot_id
        self.timeout = timeout

    @classmethod
    def _split_recap(cls, message: str) -> list[str]:
        """Split the recap at the last word boundary before the GroupMe limit."""
        remaining = message.strip()
        messages = []
        while len(remaining) > cls.MAX_MESSAGE_LENGTH:
            split_at = cls.MAX_MESSAGE_LENGTH
            while split_at > 0 and not remaining[split_at].isspace():
                split_at -= 1
            if split_at == 0:
                raise ValueError(
                    "A single word exceeds GroupMe's 1,000-character message limit."
                )
            messages.append(remaining[:split_at].rstrip())
            remaining = remaining[split_at:].lstrip()
        if remaining:
            messages.append(remaining)
        return messages

    def send_message(self, message: str) -> None:
        """Post the recap in word-boundary chunks that fit GroupMe's limit."""
        if not self.bot_id:
            raise ValueError("Set GROUPME_BOT_ID to send a message to GroupMe.")
        if not message.strip():
            raise ValueError("Cannot send an empty GroupMe message.")

        for chunk in self._split_recap(message):
            response = requests.post(
                self.POST_URL,
                json={"bot_id": self.bot_id, "text": chunk},
                timeout=self.timeout,
            )
            response.raise_for_status()
            if not response.content:
                continue

            try:
                payload = response.json()
            except ValueError:
                # Some successful bot posts return an empty or non-JSON body.
                continue

            if isinstance(payload, dict):
                meta = payload.get("meta", {})
                if isinstance(meta, dict) and meta.get("code", 200) >= 400:
                    raise RuntimeError(
                        f"GroupMe rejected the message: {meta.get('errors', payload)}"
                    )
