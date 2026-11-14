import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from django.utils import timezone
from django.db.models import Q

from apps.opportunities.models import Opportunity, OpportunityApplication
from apps.profiles.models import Profile
from apps.skills.models import UserSkill


def _normal(value):
    return " ".join((value or "").casefold().split())


def opportunity_recommendations(user, limit=10):
    profile = getattr(user, "profile", None)
    user_skills = list(UserSkill.objects.filter(user=user).select_related("skill"))
    interests = [part.strip() for part in (profile.interests if profile else "").split(",") if part.strip()]
    if not user_skills and not interests and not user.field_of_study:
        return {"available": False, "reason": "Tambahkan keterampilan, minat, atau bidang studi pada profil untuk membuat rekomendasi.", "items": []}
    applied_ids = OpportunityApplication.objects.filter(applicant=user).values_list("opportunity_id", flat=True)
    opportunities = list(Opportunity.objects.filter(status=Opportunity.Status.OPEN, deadline__gte=timezone.localdate()).exclude(id__in=applied_ids).prefetch_related("skills").order_by("deadline", "title"))
    if not opportunities:
        return {"available": False, "reason": "Belum ada peluang aktif yang memenuhi tenggat dan status pendaftaran.", "items": []}

    user_skill_names = {_normal(item.skill.name) for item in user_skills}
    user_document = " ".join([user.field_of_study, *interests, *[item.skill.name for item in user_skills]])
    documents = [user_document] + [" ".join([op.title, op.category, op.organization, op.summary, op.description, op.eligibility, *[skill.name for skill in op.skills.all()]]) for op in opportunities]
    try:
        matrix = TfidfVectorizer(ngram_range=(1, 2), max_features=5000, strip_accents="unicode").fit_transform(documents)
        content_scores = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    except ValueError:
        content_scores = np.zeros(len(opportunities), dtype=float)
    frame = pd.DataFrame({"opportunity": opportunities, "content_similarity": content_scores})
    output = []
    for row in frame.itertuples(index=False):
        opportunity = row.opportunity
        required = list(opportunity.skills.all())
        required_names = {_normal(skill.name) for skill in required}
        matched = sorted(skill.name for skill in required if _normal(skill.name) in user_skill_names)
        missing = sorted(skill.name for skill in required if _normal(skill.name) not in user_skill_names)
        skill_match = len(matched) / len(required) if required else 0.0
        similarity = float(row.content_similarity)
        score = 0.65 * skill_match + 0.35 * similarity
        reasons = []
        if matched:
            reasons.append(f"Skill cocok: {', '.join(matched)}")
        if interests and similarity > 0:
            reasons.append("Deskripsi peluang berkaitan dengan minat atau bidang profilmu")
        if missing:
            reasons.append(f"Skill yang belum tercantum di profil: {', '.join(missing)}")
        if not required and similarity > 0:
            reasons.append("Kecocokan dihitung dari minat, bidang studi, dan deskripsi")
        output.append({"opportunity": opportunity, "score": round(score, 4), "score_pct": round(score * 100, 1), "skill_match": round(skill_match, 4), "content_similarity": round(similarity, 4), "matched_skills": matched, "missing_skills": missing, "reasons": reasons})
    output.sort(key=lambda item: (-item["score"], item["opportunity"].deadline, item["opportunity"].title.casefold()))
    for rank, item in enumerate(output[:limit], start=1):
        item["rank"] = rank
    return {"available": True, "reason": "Skor relatif dari 65% cakupan skill dan 35% cosine similarity TF-IDF pada bidang/minat/deskripsi. Skor bukan probabilitas keberhasilan.", "items": output[:limit]}


def collaborator_recommendations(user, limit=8):
    profile = getattr(user, "profile", None)
    current_skill_rows = list(UserSkill.objects.filter(user=user).select_related("skill"))
    own_skills = {_normal(item.skill.name) for item in current_skill_rows}
    interests = [item.strip() for item in (profile.interests if profile else "").split(",") if item.strip()]
    if not own_skills and not interests and not user.field_of_study:
        return {"available": False, "reason": "Tambahkan keterampilan, minat, atau bidang studi ke profil untuk menemukan kolaborator.", "items": []}
    queryset = Profile.objects.filter(
        is_available=True,
        visibility__in=[Profile.Visibility.PUBLIC, Profile.Visibility.MEMBERS],
    ).filter(
        Q(user__user_skills__isnull=False)
        | Q(user__field_of_study__gt="")
        | Q(interests__gt="")
        | Q(bio__gt="")
    ).exclude(user=user).distinct().select_related("user").prefetch_related("user__user_skills__skill")
    candidates = list(queryset)
    if not candidates:
        return {"available": False, "reason": "Belum ada profil lain yang tersedia dan terlihat untuk rekomendasi.", "items": []}
    user_doc = " ".join([user.field_of_study, *interests, *[item.skill.name for item in current_skill_rows]])
    docs = [user_doc] + [" ".join([candidate.user.field_of_study, candidate.interests, candidate.bio, *[item.skill.name for item in candidate.user.user_skills.all()]]) for candidate in candidates]
    try:
        matrix = TfidfVectorizer(ngram_range=(1, 2), max_features=5000, strip_accents="unicode").fit_transform(docs)
        similarities = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    except ValueError:
        similarities = np.zeros(len(candidates), dtype=float)
    output = []
    for candidate, similarity in zip(candidates, similarities):
        skill_rows = list(candidate.user.user_skills.all())
        candidate_skills = {_normal(item.skill.name) for item in skill_rows}
        complements = sorted(item.skill.name for item in skill_rows if _normal(item.skill.name) not in own_skills)
        complement_ratio = len(candidate_skills - own_skills) / len(candidate_skills) if candidate_skills else 0
        score = 0.6 * complement_ratio + 0.4 * float(similarity)
        reasons = []
        if complements:
            reasons.append(f"Membawa keterampilan berbeda: {', '.join(complements[:4])}")
        if similarity > 0:
            reasons.append("Minat atau bidang studi beririsan")
        output.append({"user": candidate.user, "score": round(score, 4), "score_pct": round(score * 100, 1), "skills": sorted(item.skill.name for item in skill_rows), "complementary_skills": complements, "reasons": reasons})
    output.sort(key=lambda item: (-item["score"], item["user"].get_full_name().casefold() or item["user"].username.casefold()))
    for rank, item in enumerate(output[:limit], start=1):
        item["rank"] = rank
    return {"available": True, "reason": "Skor relatif dari 60% proporsi skill kandidat yang melengkapi profilmu dan 40% cosine similarity TF-IDF. Ini ukuran eksplorasi, bukan peluang keberhasilan kolaborasi.", "items": output[:limit]}
