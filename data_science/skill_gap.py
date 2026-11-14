import numpy as np
import pandas as pd
from django.db.models import Count

from apps.opportunities.models import Opportunity, OpportunitySkillRequirement
from apps.projects.models import Project, ProjectSkillRequirement
from apps.skills.models import Skill, UserSkill


def skill_supply_demand():
    skills = list(Skill.objects.values("id", "name"))
    supply = {row["skill_id"]: row["count"] for row in UserSkill.objects.values("skill_id").annotate(count=Count("user_id", distinct=True))}
    opportunity_demand = {
        row["skill_id"]: row["count"]
        for row in OpportunitySkillRequirement.objects.filter(opportunity__status=Opportunity.Status.OPEN).values("skill_id").annotate(count=Count("opportunity_id", distinct=True))
    }
    project_demand = {
        row["skill_id"]: row["count"]
        for row in ProjectSkillRequirement.objects.filter(project__status__in=[Project.Status.PLANNING, Project.Status.ACTIVE]).values("skill_id").annotate(count=Count("project_id", distinct=True))
    }
    rows = [{
        "skill_id": skill["id"],
        "skill": skill["name"],
        "supply": supply.get(skill["id"], 0),
        "opportunity_demand": opportunity_demand.get(skill["id"], 0),
        "project_demand": project_demand.get(skill["id"], 0),
    } for skill in skills]
    frame = pd.DataFrame(rows, columns=["skill_id", "skill", "supply", "opportunity_demand", "project_demand"])
    if frame.empty:
        frame["demand"] = pd.Series(dtype="int64")
        frame["gap"] = pd.Series(dtype="int64")
        frame["gap_ratio"] = pd.Series(dtype="float64")
        return frame
    frame["demand"] = frame["opportunity_demand"] + frame["project_demand"]
    frame["gap"] = np.maximum(0, frame["demand"].to_numpy() - frame["supply"].to_numpy())
    frame["gap_ratio"] = np.divide(frame["gap"], frame["demand"], out=np.zeros(len(frame), dtype=float), where=frame["demand"].to_numpy() > 0)
    return frame.sort_values(["demand", "gap", "skill"], ascending=[False, False, True]).reset_index(drop=True)


def skill_gap_summary(frame=None):
    frame = skill_supply_demand() if frame is None else frame
    if frame.empty or int(frame["supply"].sum() + frame["demand"].sum()) == 0:
        return {"available": False, "reason": "Data skill profil dan kebutuhan peluang/proyek belum tersedia.", "rows": [], "top_available": [], "high_gap": [], "formula": "Gap = max(0, kebutuhan aktif − jumlah profil yang mencantumkan skill). Rasio gap = Gap ÷ kebutuhan aktif; ini indikator pasokan, bukan peluang keberhasilan."}
    rows = frame.to_dict(orient="records")
    top_available = frame.sort_values(["supply", "skill"], ascending=[False, True]).head(8).to_dict(orient="records")
    high_gap = frame[(frame["demand"] > 0) & (frame["gap"] > 0)].sort_values(["gap", "gap_ratio", "skill"], ascending=[False, False, True]).head(8).to_dict(orient="records")
    return {"available": True, "rows": rows, "top_available": top_available, "high_gap": high_gap, "formula": "Gap = max(0, kebutuhan aktif − jumlah profil yang mencantumkan skill). Rasio gap = Gap ÷ kebutuhan aktif; ini indikator pasokan, bukan peluang keberhasilan."}
