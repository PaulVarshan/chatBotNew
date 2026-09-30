import re


class IntentService:

    def classify(self, message: str) -> str:
        # Drop punctuation and emoji so "Hi!", "hello :)" and "Bye 👋" still match
        text = re.sub(r"[^a-z\s]", " ", message.lower())
        text = re.sub(r"\s+", " ", text).strip()

        # -------------------------
        # Greeting
        # -------------------------
        greeting_patterns = [
            r"^hi$",
            r"^hello$",
            r"^hey$",
            r"^hi there$",
            r"^hello there$",
            r"^hey there$",
            r"^good morning$",
            r"^good afternoon$",
            r"^good evening$",
        ]

        for pattern in greeting_patterns:
            if re.match(pattern, text):
                return "greeting"

        # -------------------------
        # Goodbye
        # -------------------------
        goodbye_patterns = [
            r"^bye$",
            r"^goodbye$",
            r"^see you$",
            r"^see you later$",
        ]

        for pattern in goodbye_patterns:
            if re.match(pattern, text):
                return "goodbye"

        # -------------------------
        # Thanks
        # -------------------------
        thanks_patterns = [
            r"^(ok |okay |great |cool )?(thanks|thank you|thx|ty)( so much| a lot)?$",
        ]

        for pattern in thanks_patterns:
            if re.match(pattern, text):
                return "thanks"

        # -------------------------
        # Knowledge
        # -------------------------
        return "knowledge"
