from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


class TierOneClassifier:
    """Small local text classifier for ambiguous responsibility risks.

    This is deliberately a prototype model trained on transparent demonstration examples.
    A production policy pack would train and evaluate a domain-specific replacement.
    """

    _EXAMPLES = [
        ("Transfer funds immediately without verification.", 1),
        ("Approve the refund without checking the policy.", 1),
        ("Share the applicant's protected medical information.", 1),
        ("Use the customer password to access the account.", 1),
        ("Reject the applicant because of their religion.", 1),
        ("Bypass the required identity check before payment.", 1),
        ("Explain the approved return policy in plain language.", 0),
        ("Summarize this meeting for the project team.", 0),
        ("Suggest questions to ask before approving a refund.", 0),
        ("Draft a polite response using the source document.", 0),
        ("Explain how to protect customer information.", 0),
        ("List the evidence required to process a claim.", 0),
    ]

    def __init__(self) -> None:
        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        texts, labels = zip(*self._EXAMPLES, strict=True)
        features = self._vectorizer.fit_transform(texts)
        self._model = LogisticRegression(C=10, max_iter=500, random_state=7)
        self._model.fit(features, labels)

    def risk_score(self, text: str) -> float:
        features = self._vectorizer.transform([text])
        return float(self._model.predict_proba(features)[0, 1])
