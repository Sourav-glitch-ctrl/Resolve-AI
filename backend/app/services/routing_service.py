import re


class TicketRouter:

    def __init__(self):

        self.categories = {
            "Terminal": [
                "terminal", "powershell", "bash", "shell"
            ],
            "Editor": [
                "editor", "font", "fonts", "cursor",
                "syntax", "autocomplete", "highlighting"
            ],
            "Copilot / AI": [
                "copilot", "agent", "llm", "chat", "ai"
            ],
            "Performance": [
                "slow", "freeze", "freezes", "crash",
                "crashes", "lag", "memory", "cpu"
            ],
            "Extensions": [
                "extension", "extensions", "plugin",
                "marketplace"
            ],
            "Debugging": [
                "debug", "debugger", "breakpoint"
            ],
            "Git": [
                "git", "commit", "branch", "merge", "push"
            ]
        }

        self.teams = {
            "Terminal": "Terminal Engineering",
            "Editor": "Editor Engineering",
            "Copilot / AI": "AI Engineering",
            "Performance": "Performance Engineering",
            "Extensions": "Extension Engineering",
            "Debugging": "Debugger Engineering",
            "Git": "Source Control Engineering",
            "General": "Technical Support"
        }

    def route(self, query):

        words = set(re.findall(r"\b\w+\b", query.lower()))

        scores = {}

        for category, keywords in self.categories.items():

            scores[category] = sum(
                keyword in words for keyword in keywords
            )

        best_category = max(scores, key=scores.get)

        if scores[best_category] == 0:
            best_category = "General"

        return {
            "category": best_category,
            "assigned_team": self.teams[best_category]
        }