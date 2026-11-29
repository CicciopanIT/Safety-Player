class SafetyEngine:

    ACTION_IGNORE = "IGNORE"
    ACTION_SKIP = "SKIP"
    ACTION_MUTE = "MUTE"

    def __init__(self):

        self.rules = {
            ("VIDEO", "simple_cut"): self.ACTION_SKIP,
            ("VIDEO", "violence"): self.ACTION_SKIP,
            ("VIDEO", "sex"): self.ACTION_SKIP,
            ("AUDIO", "profanity"): self.ACTION_MUTE
        }

    def get_action(self, marker):

        marker_type = marker.get("type")
        category = marker.get("category")

        return self.rules.get(
            (marker_type, category),
            self.ACTION_IGNORE
        )