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


PROFICIENCY_WEIGHT = {"beginner": 0.4, "intermediate": 0.65, "advanced": 0.85, "expert": 1.0}
PROFICIENCY_RANK = {"beginner": 1, "intermediate": 2, "advanced": 3, "expert": 4}


def _text_similarity(user, documents):
    profile = getattr(user, "profile", None)
    interests = [part.strip() for part in (profile.interests if profile else "").split(",") if part.strip()]
    user_doc = " ".join([user.field_of_study, *interests])
    try:
        matrix = TfidfVectorizer(ngram_range=(1, 2), max_features=5000, strip_accents="unicode").fit_transform([user_doc, *documents])
        return cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    except ValueError:
        return np.zeros(len(documents), dtype=float)


def _has_profile_data(user):
    profile = getattr(user, "profile", None)
    return bool(user.field_of_study or (profile and profile.interests.strip()) or UserSkill.objects.filter(user=user).exists())


def project_match(user, project):
    """Return explainable individual and current-team fit; scores are relative, not probabilities."""
    user_rows = list(UserSkill.objects.filter(user=user).select_related("skill"))
    user_weights = {_normal(row.skill.name): PROFICIENCY_WEIGHT[row.proficiency] for row in user_rows}
    requirements = list(project.skill_requirements.select_related("skill"))
    required_names = {_normal(row.skill.name): row.skill.name for row in requirements}
    requirement_weights = {_normal(row.skill.name): 1.0 if row.is_required else 0.5 for row in requirements}
    matched = sorted(required_names[key] for key in required_names.keys() & user_weights.keys())
    missing = sorted(required_names[key] for key in required_names.keys() - user_weights.keys())
    total_weight = sum(requirement_weights.values())
    skill_fit = sum(requirement_weights[key] * user_weights.get(key, 0) for key in required_names) / total_weight if total_weight else 0

    memberships = project._prefetched_objects_cache.get("memberships") if hasattr(project, "_prefetched_objects_cache") else None
    if memberships is None:
        memberships = ProjectMember.objects.filter(project=project).select_related("user").prefetch_related("user__user_skills__skill")
    memberships = list(memberships)
    pending_count = getattr(project, "pending_count", None)
    if pending_count is None:
        pending_count = CollaborationRequest.objects.filter(project=project, status=CollaborationRequest.Status.PENDING).count()
    team_skill_weights = {}
    for membership in memberships:
        for row in membership.user.user_skills.all():
            key = _normal(row.skill.name)
            team_skill_weights[key] = max(team_skill_weights.get(key, 0), PROFICIENCY_WEIGHT[row.proficiency])
    covered = sorted(required_names[key] for key in required_names.keys() & team_skill_weights.keys())
    team_missing = sorted(required_names[key] for key in required_names.keys() - team_skill_weights.keys())
    initial_coverage = sum(requirement_weights[key] for key in required_names.keys() & team_skill_weights.keys()) / total_weight if total_weight else 0
    added_keys = (required_names.keys() - team_skill_weights.keys()) & user_weights.keys()
    added = sorted(required_names[key] for key in added_keys)
    contribution = sum(requirement_weights[key] for key in added_keys) / total_weight if total_weight else 0
    team_after = min(1, initial_coverage + contribution)
    document = " ".join([project.title, project.category, project.description])
    similarity = float(_text_similarity(user, [document])[0])
    personalized = _has_profile_data(user)
    individual = (0.65 * skill_fit + 0.35 * similarity if required_names else similarity) if personalized else None
    team_fit = (0.70 * contribution + 0.20 * similarity + 0.10 * skill_fit if required_names else similarity) if personalized else None
    return {
        "personalized": personalized,
        "score": round(individual, 4) if individual is not None else None, "score_pct": round(individual * 100, 1) if individual is not None else None,
        "team_score": round(team_fit, 4) if team_fit is not None else None, "team_score_pct": round(team_fit * 100, 1) if team_fit is not None else None,
        "matched_skills": matched, "missing_skills": missing, "team_covered": covered,
        "team_missing": team_missing, "contributes": added,
        "team_coverage_pct": round(initial_coverage * 100, 1), "team_coverage_after_pct": round(team_after * 100, 1),
        "member_count": len(memberships), "pending_count": pending_count,
        "vacancies": 1 if project.max_members is None else max(0, project.max_members - len(memberships) - pending_count),
        "reasons": ([f"Skill sesuai: {', '.join(matched)}"] if matched else []) + ([f"Melengkapi tim dengan: {', '.join(added)}"] if added else []) + ([f"Skill proyek yang belum tercantum di profil: {', '.join(missing)}"] if missing else []),
    }


def opportunity_match(user, opportunity):
    user_rows = list(UserSkill.objects.filter(user=user).select_related("skill"))
    user_weights = {_normal(row.skill.name): PROFICIENCY_WEIGHT[row.proficiency] for row in user_rows}
    user_levels = {_normal(row.skill.name): PROFICIENCY_RANK[row.proficiency] for row in user_rows}
    requirements = list(opportunity.opportunityskillrequirement_set.select_related("skill"))
    matched, missing = [], []
    weighted_coverage = total_weight = 0.0
    for requirement in requirements:
        key = _normal(requirement.skill.name)
        importance = 1.0 if requirement.is_required else 0.5
        total_weight += importance
        minimum = PROFICIENCY_RANK.get((requirement.minimum_proficiency or "").casefold(), 0)
        proficiency = user_weights.get(key)
        if proficiency is not None and user_levels.get(key, 0) >= minimum:
            matched.append(requirement.skill.name)
            weighted_coverage += importance * proficiency
        else:
            missing.append(requirement.skill.name)
    matched.sort()
    missing.sort()
    skill_fit = weighted_coverage / total_weight if total_weight else 0
    document = " ".join([opportunity.title, opportunity.category, opportunity.organization, opportunity.summary, opportunity.description, opportunity.eligibility])
    similarity = float(_text_similarity(user, [document])[0])
    score = (0.65 * skill_fit + 0.35 * similarity if requirements else similarity) if _has_profile_data(user) else None
    reasons = []
    if matched:
        reasons.append(f"Skill sesuai: {', '.join(matched)}")
    if missing:
        reasons.append(f"Persyaratan skill yang belum tercantum: {', '.join(missing)}")
    if similarity > 0:
        reasons.append("Tema, bidang studi, atau persyaratan memiliki relevansi tekstual")
    return {"score": score, "score_pct": round(score * 100, 1) if score is not None else None, "skill_match": skill_fit, "content_similarity": similarity, "matched_skills": matched, "missing_skills": missing, "reasons": reasons}


def person_match(user, candidate):
    if not _has_profile_data(user):
        return {"score_pct": None, "same_skills": [], "complementary_skills": [], "topic_similarity": 0.0}
    own_rows = list(UserSkill.objects.filter(user=user).select_related("skill"))
    own = {_normal(row.skill.name) for row in own_rows}
    candidate_rows = list(UserSkill.objects.filter(user=candidate).select_related("skill"))
    candidate_names = {_normal(row.skill.name) for row in candidate_rows}
    complement = len(candidate_names - own) / len(candidate_names) if candidate_names else 0
    same_skills = sorted(row.skill.name for row in candidate_rows if _normal(row.skill.name) in own)
    complementary_skills = sorted(row.skill.name for row in candidate_rows if _normal(row.skill.name) not in own)
    shared_ratio = len(candidate_names & own) / len(candidate_names | own) if candidate_names | own else 0
    profile = getattr(candidate, "profile", None)
    document = " ".join([candidate.field_of_study, profile.interests if profile else "", profile.bio if profile else ""])
    similarity = float(_text_similarity(user, [document])[0])
    score = 0.35 * complement + 0.25 * shared_ratio + 0.40 * similarity
    return {"score_pct": round(score * 100, 1), "same_skills": same_skills, "complementary_skills": complementary_skills, "topic_similarity": round(similarity, 4)}


def project_recommendations(user, limit=10):
    if not _has_profile_data(user):
        return {"available": False, "reason": "Lengkapi bidang studi, minat, atau keterampilan profil untuk melihat rekomendasi proyek.", "items": []}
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
    items.sort(key=lambda item: (-item["team_score"], -item["score"], item["project"].title.casefold()))
    for rank, item in enumerate(items[:limit], start=1):
        item["rank"] = rank
    return {"available": bool(items), "reason": "Skor proyek: 65% cakupan kebutuhan skill (wajib berbobot penuh, opsional setengah) dan 35% relevansi topik. Skor kandidat dengan tim: 70% skill baru yang menutup gap, 20% relevansi topik, 10% cakupan skill individu. Skill dipertimbangkan sekali saja; bukan probabilitas keberhasilan.", "items": items[:limit]}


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

    output = []
    for opportunity in opportunities:
        required = list(opportunity.skills.all())
        fit = opportunity_match(user, opportunity)
        matched, missing = fit["matched_skills"], fit["missing_skills"]
        skill_match, similarity, score = fit["skill_match"], fit["content_similarity"], fit["score"]
        reasons = []
        if matched:
            reasons.append(f"Skill sesuai: {', '.join(matched)}")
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
    return {"available": True, "reason": "Skor relatif: 65% cakupan skill berbobot proficiency dan tingkat persyaratan, ditambah 35% cosine similarity pada topik, bidang, dan kriteria. Skill tidak dihitung ulang dalam similarity; skor bukan probabilitas keberhasilan.", "items": output[:limit]}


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
    output = []
    for candidate in candidates:
        skill_rows = list(candidate.user.user_skills.all())
        fit = person_match(user, candidate.user)
        complements = fit["complementary_skills"]
        similarity = fit["topic_similarity"]
        score = fit["score_pct"] / 100
        reasons = []
        if complements:
            reasons.append(f"Membawa keterampilan berbeda: {', '.join(complements[:4])}")
        if similarity > 0:
            reasons.append("Minat atau bidang studi beririsan")
        output.append({"user": candidate.user, "score": round(score, 4), "score_pct": round(score * 100, 1), "skills": sorted(item.skill.name for item in skill_rows), "complementary_skills": complements, "reasons": reasons})
    output.sort(key=lambda item: (-item["score"], item["user"].get_full_name().casefold() or item["user"].username.casefold()))
    for rank, item in enumerate(output[:limit], start=1):
        item["rank"] = rank
    return {"available": True, "reason": "Skor orang: 35% skill pelengkap, 25% skill yang sama secara proporsional, dan 40% relevansi teks bidang/minat/bio. Ini ukuran eksplorasi, bukan peluang keberhasilan kolaborasi.", "items": output[:limit]}
