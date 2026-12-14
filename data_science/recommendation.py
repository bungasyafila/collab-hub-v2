import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from django.utils import timezone
from django.db.models import Count, Q

from apps.opportunities.models import Opportunity, OpportunityApplication
from apps.profiles.models import Profile
from apps.skills.models import UserSkill
from apps.projects.models import CollaborationRequest, Project, ProjectMember


def _normal(value):
    return " ".join((value or "").casefold().split())


def _profile_bio(user):
    profile = getattr(user, "profile", None)
    return profile.bio.strip() if profile and profile.bio else ""


def _tfidf_similarities(source_text, documents):
    documents = [document.strip() for document in documents]
    if not source_text.strip() or not documents:
        return np.zeros(len(documents), dtype=float)
    try:
        matrix = TfidfVectorizer(ngram_range=(1, 2), max_features=5000, strip_accents="unicode").fit_transform([source_text, *documents])
        return cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    except ValueError:
        return np.zeros(len(documents), dtype=float)


def project_match(user, project):
    """Score personal and team fit from skill ownership only."""
    user_rows = list(UserSkill.objects.filter(user=user).select_related("skill"))
    user_skill_names = {_normal(row.skill.name) for row in user_rows}
    requirements = list(project.skill_requirements.select_related("skill"))
    required_names = {_normal(row.skill.name): row.skill.name for row in requirements}
    requirement_weights = {_normal(row.skill.name): 1.0 if row.is_required else 0.5 for row in requirements}
    matched = sorted(required_names[key] for key in required_names.keys() & user_skill_names)
    missing = sorted(required_names[key] for key in required_names.keys() - user_skill_names)
    total_weight = sum(requirement_weights.values())
    skill_fit = sum(requirement_weights[key] for key in required_names.keys() & user_skill_names) / total_weight if total_weight else 0

    memberships = project._prefetched_objects_cache.get("memberships") if hasattr(project, "_prefetched_objects_cache") else None
    if memberships is None:
        memberships = ProjectMember.objects.filter(project=project).select_related("user").prefetch_related("user__user_skills__skill")
    memberships = list(memberships)
    pending_count = getattr(project, "pending_count", None)
    if pending_count is None:
        pending_count = CollaborationRequest.objects.filter(project=project, status=CollaborationRequest.Status.PENDING).count()
    team_skill_names = set()
    for membership in memberships:
        for row in membership.user.user_skills.all():
            team_skill_names.add(_normal(row.skill.name))
    covered_keys = required_names.keys() & team_skill_names
    covered = sorted(required_names[key] for key in covered_keys)
    team_missing = sorted(required_names[key] for key in required_names.keys() - team_skill_names)
    initial_coverage = sum(requirement_weights[key] for key in covered_keys) / total_weight if total_weight else 0
    added_keys = (required_names.keys() - team_skill_names) & user_skill_names
    added = sorted(required_names[key] for key in added_keys)
    contribution = sum(requirement_weights[key] for key in added_keys) / total_weight if total_weight else 0
    team_after = min(1, initial_coverage + contribution)
    personalized = bool(user_skill_names)
    personal_match_available = bool(user_skill_names and required_names)
    individual = skill_fit if personal_match_available else None
    team_fit = (contribution if required_names else 0.0) if personalized else None
    return {
        "personalized": personalized,
        "personal_match_available": personal_match_available,
        "team_match_available": personal_match_available,
        "score": round(individual, 4) if individual is not None else None, "score_pct": round(individual * 100, 1) if individual is not None else None,
        "team_score": round(team_fit, 4) if team_fit is not None else None, "team_score_pct": round(team_fit * 100, 1) if team_fit is not None else None,
        "matched_skills": matched, "missing_skills": missing, "team_covered": covered,
        "team_missing": team_missing, "contributes": added,
        "team_coverage_pct": round(initial_coverage * 100, 1), "team_coverage_after_pct": round(team_after * 100, 1),
        "member_count": len(memberships), "pending_count": pending_count,
        "vacancies": 1 if project.max_members is None else max(0, project.max_members - len(memberships) - pending_count),
        "reasons": ([f"Skill sesuai: {', '.join(matched)}"] if matched else []) + ([f"Melengkapi tim dengan: {', '.join(added)}"] if added else []) + ([f"Skill proyek yang belum tercantum di profil: {', '.join(missing)}"] if missing else []),
    }


def opportunity_match(user, opportunity, text_similarity=None):
    user_rows = list(UserSkill.objects.filter(user=user).select_related("skill"))
    user_skills = {_normal(row.skill.name) for row in user_rows}
    requirements = list(opportunity.opportunityskillrequirement_set.select_related("skill"))
    bio = _profile_bio(user)
    description = " ".join([opportunity.summary, opportunity.description])
    similarity = float(_tfidf_similarities(bio, [description])[0]) if text_similarity is None else text_similarity
    matched, missing = [], []
    weighted_coverage = total_weight = 0.0
    for requirement in requirements:
        key = _normal(requirement.skill.name)
        importance = 1.0 if requirement.is_required else 0.5
        total_weight += importance
        if key in user_skills:
            matched.append(requirement.skill.name)
            weighted_coverage += importance
        else:
            missing.append(requirement.skill.name)
    matched.sort()
    missing.sort()
    skill_fit = weighted_coverage / total_weight if total_weight else 0
    if requirements and (user_skills or bio):
        score = 0.80 * skill_fit + 0.20 * similarity
    elif bio:
        score = similarity
    else:
        score = None
    reasons = []
    if matched:
        reasons.append(f"Skill sesuai: {', '.join(matched)}")
    if missing:
        reasons.append(f"Persyaratan skill yang belum tercantum: {', '.join(missing)}")
    if similarity > 0:
        reasons.append("Bio profil relevan dengan deskripsi peluang")
    return {"score": score, "score_pct": round(score * 100, 1) if score is not None else None, "skill_match": skill_fit, "text_similarity": similarity, "match_available": score is not None, "personalized": bool(user_skills or bio), "matched_skills": matched, "missing_skills": missing, "reasons": reasons}


def person_match(user, candidate, text_similarity=None):
    own_rows = list(UserSkill.objects.filter(user=user).select_related("skill"))
    own = {_normal(row.skill.name) for row in own_rows}
    candidate_rows = list(UserSkill.objects.filter(user=candidate).select_related("skill"))
    candidate_names = {_normal(row.skill.name) for row in candidate_rows}
    source_bio = _profile_bio(user)
    candidate_bio = _profile_bio(candidate)
    similarity = float(_tfidf_similarities(source_bio, [candidate_bio])[0]) if text_similarity is None else text_similarity
    if (not own and not source_bio) or (not candidate_names and not candidate_bio):
        return {"score_pct": None, "same_skills": [], "complementary_skills": []}
    complement = len(candidate_names - own) / len(candidate_names) if candidate_names else 0
    same_skills = sorted(row.skill.name for row in candidate_rows if _normal(row.skill.name) in own)
    complementary_skills = sorted(row.skill.name for row in candidate_rows if _normal(row.skill.name) not in own)
    shared_ratio = len(candidate_names & own) / len(candidate_names | own) if candidate_names | own else 0
    skill_synergy = (0.35 * complement + 0.25 * shared_ratio) / 0.60
    score = 0.80 * skill_synergy + 0.20 * similarity
    return {"score_pct": round(score * 100, 1), "same_skills": same_skills, "complementary_skills": complementary_skills, "topic_similarity": round(similarity, 4)}


def project_recommendations(user, limit=10):
    if not UserSkill.objects.filter(user=user).exists():
        return {"available": False, "reason": "Tambahkan keterampilan ke profil untuk melihat kecocokan proyek.", "items": []}
    pending_ids = CollaborationRequest.objects.filter(requester=user, status=CollaborationRequest.Status.PENDING).values_list("project_id", flat=True)
    projects = list(Project.objects.filter(visibility=Project.Visibility.PUBLIC, status__in=[Project.Status.PLANNING, Project.Status.ACTIVE]).exclude(owner=user).exclude(memberships__user=user).exclude(pk__in=pending_ids).distinct().annotate(pending_count=Count("join_requests", filter=Q(join_requests__status=CollaborationRequest.Status.PENDING), distinct=True)).prefetch_related("skills", "memberships__user__user_skills__skill").order_by("-updated_at"))
    if not projects:
        return {"available": False, "reason": "Belum ada proyek publik yang menerima kolaborasi.", "items": []}
    items = []
    for project in projects:
        fit = project_match(user, project)
        if fit["vacancies"] <= 0:
            continue
        items.append({"project": project, **fit})
    items.sort(key=lambda item: (-(item["team_score"] or 0), item["project"].title.casefold()))
    for rank, item in enumerate(items[:limit], start=1):
        item["rank"] = rank
    return {"available": bool(items), "reason": "Skor kecocokan hanya berdasarkan skill yang tercantum. Skill wajib berbobot penuh dan skill opsional setengah; level kemampuan maupun kemiripan teks tidak dihitung.", "items": items[:limit]}


def opportunity_recommendations(user, limit=10):
    user_skills = list(UserSkill.objects.filter(user=user).select_related("skill"))
    bio = _profile_bio(user)
    if not user_skills and not bio:
        return {"available": False, "reason": "Tambahkan keterampilan atau deskripsi bio ke profil untuk membuat rekomendasi peluang.", "items": []}
    applied_ids = OpportunityApplication.objects.filter(applicant=user).values_list("opportunity_id", flat=True)
    opportunities = list(Opportunity.objects.filter(status=Opportunity.Status.OPEN, deadline__gte=timezone.localdate()).exclude(id__in=applied_ids).prefetch_related("skills").order_by("deadline", "title"))
    if not opportunities:
        return {"available": False, "reason": "Belum ada peluang aktif yang memenuhi tenggat dan status pendaftaran.", "items": []}

    similarities = _tfidf_similarities(bio, [" ".join([opportunity.summary, opportunity.description]) for opportunity in opportunities])
    output = []
    for opportunity, similarity in zip(opportunities, similarities):
        fit = opportunity_match(user, opportunity, text_similarity=float(similarity))
        matched, missing = fit["matched_skills"], fit["missing_skills"]
        skill_match, score = fit["skill_match"], fit["score"]
        output.append({"opportunity": opportunity, "score": round(score, 4) if score is not None else None, "score_pct": round(score * 100, 1) if score is not None else None, "match_available": fit["match_available"], "personalized": fit["personalized"], "skill_match": round(skill_match, 4), "text_similarity": fit["text_similarity"], "matched_skills": matched, "missing_skills": missing, "reasons": fit["reasons"]})
    output.sort(key=lambda item: (-(item["score"] or 0), item["opportunity"].deadline, item["opportunity"].title.casefold()))
    for rank, item in enumerate(output[:limit], start=1):
        item["rank"] = rank
    return {"available": True, "reason": "Ranking peluang: 80% kepemilikan skill (wajib 1, opsional 0,5) dan 20% kemiripan TF-IDF antara bio profil dengan ringkasan/deskripsi peluang. Level kemampuan tidak dihitung; peluang tanpa kebutuhan skill memakai kemiripan TF-IDF bio saja.", "items": output[:limit]}


def collaborator_recommendations(user, limit=8):
    current_skill_rows = list(UserSkill.objects.filter(user=user).select_related("skill"))
    own_skills = {_normal(item.skill.name) for item in current_skill_rows}
    source_bio = _profile_bio(user)
    if not own_skills and not source_bio:
        return {"available": False, "reason": "Tambahkan keterampilan atau deskripsi bio ke profil untuk menemukan kolaborator.", "items": []}
    queryset = Profile.objects.filter(
        is_available=True,
        visibility__in=[Profile.Visibility.PUBLIC, Profile.Visibility.MEMBERS],
    ).filter(
        Q(user__user_skills__isnull=False) | Q(bio__gt="")
    ).exclude(user=user).distinct().select_related("user").prefetch_related("user__user_skills__skill")
    candidates = list(queryset)
    if not candidates:
        return {"available": False, "reason": "Belum ada profil lain yang tersedia dan terlihat untuk rekomendasi.", "items": []}
    similarities = _tfidf_similarities(source_bio, [candidate.bio for candidate in candidates])
    output = []
    for candidate, similarity in zip(candidates, similarities):
        skill_rows = list(candidate.user.user_skills.all())
        fit = person_match(user, candidate.user, text_similarity=float(similarity))
        complements = fit["complementary_skills"]
        score = fit["score_pct"] / 100 if fit["score_pct"] is not None else 0
        reasons = []
        if complements:
            reasons.append(f"Membawa keterampilan berbeda: {', '.join(complements[:4])}")
        if similarity > 0:
            reasons.append("Bio memiliki topik atau istilah yang relevan")
        output.append({"user": candidate.user, "score": round(score, 4), "score_pct": round(score * 100, 1), "skills": sorted(item.skill.name for item in skill_rows), "complementary_skills": complements, "reasons": reasons})
    output.sort(key=lambda item: (-item["score"], item["user"].get_full_name().casefold() or item["user"].username.casefold()))
    for rank, item in enumerate(output[:limit], start=1):
        item["rank"] = rank
    return {"available": True, "reason": "Ranking rekan: 80% sinergi skill (skill pelengkap dan skill yang sama) dan 20% kemiripan TF-IDF antar bio profil. Level kemampuan tidak dihitung.", "items": output[:limit]}
