import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from apps.accounts.models import User
from apps.profiles.models import Profile
from apps.skills.models import UserSkill
from apps.analytics.models import ModelRun

PROFICIENCY_WEIGHT = {"beginner": 0.4, "intermediate": 0.65, "advanced": 0.85, "expert": 1.0}


def build_student_clusters(actor=None, minimum_users=6):
    profiles = list(Profile.objects.filter(
        user__role=User.Role.STUDENT,
        visibility__in=[Profile.Visibility.PUBLIC, Profile.Visibility.MEMBERS],
    ).select_related("user").prefetch_related("user__user_skills__skill"))
    rows, user_lookup = [], []
    feature_names = sorted({item.skill.normalized_name for profile in profiles for item in profile.user.user_skills.all()})
    if not feature_names:
        result = {"status": "insufficient_data", "reason": "Profil belum memiliki keterampilan terstruktur.", "users": len(profiles), "clusters": []}
        _record(actor, result, {}, {"features": 0, "eligible_profiles": len(profiles)})
        return result
    for profile in profiles:
        skill_map = {item.skill.normalized_name: PROFICIENCY_WEIGHT[item.proficiency] for item in profile.user.user_skills.all()}
        rows.append({name: skill_map.get(name, 0.0) for name in feature_names})
        user_lookup.append(profile.user_id)
    frame = pd.DataFrame(rows, columns=feature_names, index=user_lookup).fillna(0)
    distinct = int(frame.drop_duplicates().shape[0])
    if len(frame) < minimum_users or distinct < 2:
        result = {"status": "insufficient_data", "reason": f"Diperlukan minimal {minimum_users} profil dengan variasi skill yang cukup; ditemukan {len(frame)} profil dan {distinct} pola.", "users": len(frame), "clusters": []}
        _record(actor, result, {}, {"features": len(feature_names), "eligible_profiles": len(frame), "distinct_vectors": distinct})
        return result
    scaled = StandardScaler().fit_transform(frame.to_numpy(dtype=float))
    max_k = min(6, len(frame) - 1, distinct)
    candidates = []
    for k in range(2, max_k + 1):
        model = KMeans(n_clusters=k, n_init=10, random_state=42)
        labels = model.fit_predict(scaled)
        if len(set(labels)) < 2:
            continue
        score = float(silhouette_score(scaled, labels))
        candidates.append((score, k, labels, model))
    if not candidates:
        result = {"status": "insufficient_data", "reason": "Tidak ditemukan pembagian cluster yang dapat dievaluasi.", "users": len(frame), "clusters": []}
        _record(actor, result, {}, {"features": len(feature_names), "eligible_profiles": len(frame), "distinct_vectors": distinct})
        return result
    score, k, labels, model = max(candidates, key=lambda row: (row[0], -row[1]))
    coordinates = PCA(n_components=2, random_state=42).fit_transform(scaled) if scaled.shape[1] >= 2 else np.column_stack([scaled[:, 0], np.zeros(len(scaled))])
    scatter_points = [{"x": round(float(point[0]), 4), "y": round(float(point[1]), 4), "cluster": int(label)} for point, label in zip(coordinates, labels)]
    clusters = []
    for cluster_id in range(k):
        member_indexes = np.where(labels == cluster_id)[0]
        mean_skill = frame.iloc[member_indexes].mean(axis=0).sort_values(ascending=False)
        top_skills = [{"skill": name, "mean_proficiency": round(float(value), 3)} for name, value in mean_skill.items() if value > 0][:5]
        clusters.append({"cluster": cluster_id, "members": int(len(member_indexes)), "dominant_skills": top_skills})
    result = {"status": "succeeded", "reason": "K-Means pada vektor skill proficiency yang diskalakan; cluster adalah segmentasi eksploratif, bukan label akademik.", "users": len(frame), "clusters": clusters, "n_clusters": k, "silhouette_score": round(score, 4), "candidate_scores": [{"k": candidate_k, "silhouette": round(candidate_score, 4)} for candidate_score, candidate_k, _, _ in candidates], "scatter_points": scatter_points}
    _record(actor, result, {"n_clusters": k, "random_state": 42, "n_init": 10, "scaler": "StandardScaler"}, {"features": len(feature_names), "eligible_profiles": len(frame), "distinct_vectors": distinct, "skill_names": feature_names})
    return result


def _record(actor, result, parameters, feature_summary):
    status = ModelRun.Status.SUCCEEDED if result["status"] == "succeeded" else ModelRun.Status.INSUFFICIENT_DATA
    ModelRun.objects.create(algorithm="KMeans student skill segments", feature_version="skills-proficiency-v1", status=status, parameters=parameters, metrics={key: result[key] for key in ("n_clusters", "silhouette_score", "candidate_scores", "clusters", "users", "scatter_points", "reason") if key in result}, feature_summary=feature_summary, executed_by=actor)
