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
            r"^h+i+$",
            r"^h+i+y+a+$",
            r"^h+e+l+o+$",
            r"^h+e+y+$",
            r"^y+o+$",
            r"^(h+i+|h+e+l+o+|h+e+y+) there$",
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
            r"^b+y+e+$",
            r"^good ?b+y+e+$",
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
        # Capabilities / Help
        # -------------------------
        capabilities_patterns = [
            r"^(need )?(help|helo)( me)?$",
            r"^(who|what) are (you|u)$",
            r"^what (can|do) (you|u) (do|know|offer|cover)( for me)?$",
            r"^(what|how) (can|could|do|would) (you|u) (help|helo|assist)( me)?( with)?$",
            r"^what (kind of |sort of |types of |are the )?(help|helo|things|stuff|topics|questions|support) ((can |could |do )?(you|u) |(you|u) (can |could |do ))(do|offer|give|provide|answer|cover|help( me)?( with)?)$",
        ]

        for pattern in capabilities_patterns:
            if re.match(pattern, text):
                return "capabilities"

        # -------------------------
        # Knowledge
        # -------------------------
        return "knowledge"
