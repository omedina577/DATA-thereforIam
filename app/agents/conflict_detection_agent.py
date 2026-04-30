class ConflictDetectionAgent:
    """
    Detect simple agreement/conflict patterns across retrieved chunks.
    """

    def detect_conflicts(self, chunks):
        conflicts = []
        agreements = []

        texts = []
        for chunk in chunks:
            if isinstance(chunk, dict):
                text = chunk.get("text", "")
            else:
                text = getattr(chunk, "page_content", "")
            texts.append(text.lower())

        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                a = texts[i]
                b = texts[j]

                if ("increase" in a and "decrease" in b) or ("decrease" in a and "increase" in b):
                    conflicts.append((a[:300], b[:300]))
                elif ("increase" in a and "increase" in b) or ("decrease" in a and "decrease" in b):
                    agreements.append((a[:300], b[:300]))

        return {
            "conflicts": conflicts,
            "agreements": agreements
        }