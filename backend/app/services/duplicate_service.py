class DuplicateDetector:

    def __init__(self, threshold=0.80):
        self.threshold = threshold

    def detect(self, results):

        if not results:
            return {
                "is_potential_duplicate": False,
                "status": "No reliable match",
                "similarity_score": None,
                "matched_issue": None
            }

        best_match = max(
            results,
            key=lambda issue: issue["similarity_score"]
        )

        score = best_match["similarity_score"]

        is_duplicate = score >= self.threshold

        return {
            "is_potential_duplicate": is_duplicate,
            "status": (
                "Potential duplicate"
                if is_duplicate
                else "No reliable match"
            ),
            "similarity_score": round(float(score), 4),
            "matched_issue": (
                best_match if is_duplicate else None
            )
        }