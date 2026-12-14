from apps.profiles.models import Profile
from apps.projects.models import CollaborationRequest, Project, ProjectMember
from apps.skills.models import UserSkill

def team_match(project, actor, limit=5):
    if project.status not in (Project.Status.PLANNING, Project.Status.ACTIVE):
        return {"available": False, "reason": "Proyek ini tidak menerima anggota baru.", "candidates": [], "covered": [], "missing": [], "coverage_pct": None, "initial_coverage_pct": None, "vacancies": 0}
    required = list(project.skills.all().order_by("name"))
    required_names = {skill.name.casefold(): skill.name for skill in required}
    if not required:
        return {"available": False, "reason": "Tambahkan kebutuhan skill pada proyek untuk menghitung cakupan tim.", "candidates": [], "covered": [], "missing": [], "coverage_pct": None}
    members = list(ProjectMember.objects.filter(project=project).values_list("user_id", flat=True))
    pending_requests = list(CollaborationRequest.objects.filter(project=project, status=CollaborationRequest.Status.PENDING).values_list("requester_id", flat=True))
    existing_skill_names = set(UserSkill.objects.filter(user_id__in=members).values_list("skill__normalized_name", flat=True))
    covered = sorted(name for normalized, name in required_names.items() if normalized in existing_skill_names)
    missing_keys = {normalized for normalized in required_names if normalized not in existing_skill_names}
    initial_coverage = len(covered) / len(required_names)
    vacancy = max(0, project.max_members - len(members) - len(pending_requests)) if project.max_members is not None else limit
    if not vacancy or not missing_keys:
        reason = "Kapasitas proyek telah terisi oleh anggota dan permintaan yang menunggu." if not vacancy else "Seluruh kebutuhan skill proyek sudah tercakup."
        return {"available": True, "reason": reason, "candidates": [], "covered": covered, "missing": sorted(required_names[name] for name in missing_keys), "coverage_pct": round(initial_coverage * 100, 1), "initial_coverage_pct": round(initial_coverage * 100, 1), "member_count": len(members), "pending_count": len(pending_requests), "vacancies": vacancy}

    pending_ids = pending_requests
    visible = [Profile.Visibility.PUBLIC, Profile.Visibility.MEMBERS]
    eligible = Profile.objects.filter(is_available=True, visibility__in=visible).exclude(user_id__in=[*members, *pending_ids]).select_related("user").prefetch_related("user__user_skills__skill")
    pool = []
    for profile in eligible:
        user_skills = list(profile.user.user_skills.all())
        skill_names = {item.skill.normalized_name for item in user_skills}
        if skill_names:
            pool.append({"user": profile.user, "skills": skill_names, "skill_names": [item.skill.name for item in user_skills]})

    selected, remaining = [], set(missing_keys)
    while remaining and len(selected) < min(vacancy, limit) and pool:
        ranked = []
        for candidate in pool:
            gained = remaining.intersection(candidate["skills"])
            if not gained:
                continue
            score = len(gained) / len(required_names)
            ranked.append((len(gained), candidate["user"].get_full_name().casefold() or candidate["user"].username.casefold(), candidate, gained, score))
        if not ranked:
            break
        ranked.sort(key=lambda item: (-item[0], item[1]))
        _, _, best, gained, score = ranked[0]
        before = len(required_names) - len(remaining)
        remaining -= gained
        after_coverage = (len(required_names) - len(remaining)) / len(required_names)
        selected.append({"user": best["user"], "score": round(score, 4), "score_pct": round(score * 100, 1), "contributes": sorted(required_names[name] for name in gained), "other_skills": sorted(set(best["skill_names"]) - set(required_names.values())), "coverage_gain": round((len(required_names) - len(remaining) - before) / len(required_names) * 100, 1), "team_coverage_after_pct": round(after_coverage * 100, 1)})
        pool.remove(best)

    missing = sorted(required_names[name] for name in remaining)
    return {"available": True, "reason": "Kandidat diurutkan berdasarkan jumlah skill yang menutup kebutuhan tim yang belum terpenuhi. Level kemampuan tidak memengaruhi urutan atau skor; permintaan pending memakai slot kapasitas tetapi tidak dihitung sebagai skill tim. Rekomendasi tidak menambah anggota secara otomatis.", "candidates": selected, "covered": covered, "missing": missing, "coverage_pct": round((len(required_names) - len(remaining)) / len(required_names) * 100, 1), "initial_coverage_pct": round(initial_coverage * 100, 1), "member_count": len(members), "pending_count": len(pending_requests), "vacancies": vacancy}
