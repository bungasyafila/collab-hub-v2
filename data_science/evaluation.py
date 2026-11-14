from collections import defaultdict

import numpy as np
from sklearn.metrics import ndcg_score

from apps.recommendations.models import RecommendationEvent, RecommendationFeedback


def recommendation_evaluation(k=5, minimum_feedback=10):
    feedback = list(RecommendationFeedback.objects.order_by("-created_at"))
    latest_by_pair = {}
    for item in feedback:
        latest_by_pair.setdefault((item.user_id, item.target_kind, item.target_id), item)
    feedback = list(latest_by_pair.values())
    if len(feedback) < minimum_feedback:
        return {"available": False, "status": "insufficient_feedback", "sample_size": len(feedback), "minimum_sample": minimum_feedback, "reason": f"Metrik evaluasi ditahan sampai tersedia minimal {minimum_feedback} feedback relevansi eksplisit."}
    by_user = defaultdict(list)
    for item in feedback:
        score = RecommendationEvent.objects.filter(user_id=item.user_id, target_kind=item.target_kind, target_id=item.target_id).order_by("-created_at").values_list("score", flat=True).first()
        by_user[item.user_id].append((float(score or 0), int(item.is_relevant)))
    precisions, recalls, ndcgs = [], [], []
    evaluated_users = 0
    for values in by_user.values():
        positives = sum(label for _, label in values)
        if not positives:
            continue
        values.sort(key=lambda row: -row[0])
        top = values[:k]
        precisions.append(sum(label for _, label in top) / k)
        recalls.append(sum(label for _, label in top) / positives)
        labels = np.asarray([[label for _, label in values]], dtype=float)
        scores = np.asarray([[score for score, _ in values]], dtype=float)
        ndcgs.append(float(ndcg_score(labels, scores, k=min(k, len(values)))))
        evaluated_users += 1
    if not evaluated_users:
        return {"available": False, "status": "insufficient_positive_feedback", "sample_size": len(feedback), "reason": "Feedback yang terkumpul belum memiliki contoh relevan untuk dihitung."}
    return {"available": True, "status": "evaluated", "sample_size": len(feedback), "users_evaluated": evaluated_users, "k": k, "precision_at_k": round(float(np.mean(precisions)), 4), "recall_at_k": round(float(np.mean(recalls)), 4), "ndcg_at_k": round(float(np.mean(ndcgs)), 4), "reason": "Offline evaluation memakai feedback relevansi eksplisit; hasil hanya mewakili sampel yang memberi feedback."}
