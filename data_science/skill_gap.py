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


def trending_project_skills(limit=8):
    frame = skill_supply_demand()
    if frame.empty:
        return {"common": [], "demanded": [], "gaps": [], "high_demand": [], "limited_supply": [], "balanced": [], "formula": "Klasifikasi membutuhkan data kebutuhan proyek aktif dan jumlah profil pemilik skill."}
    positive_demand = frame.loc[frame["project_demand"] > 0, "project_demand"]
    demand_threshold = float(np.quantile(positive_demand.to_numpy(), 0.75)) if len(positive_demand) else 0
    frame["gap"] = np.maximum(0, frame["project_demand"].to_numpy() - frame["supply"].to_numpy())
    frame["gap_ratio"] = np.divide(frame["gap"].to_numpy(), frame["project_demand"].to_numpy(), out=np.zeros(len(frame), dtype=float), where=frame["project_demand"].to_numpy() > 0)
    demand_max = int(frame["project_demand"].max()) if len(frame) else 0
    supply_max = int(frame["supply"].max()) if len(frame) else 0
    shared_max = max(demand_max, supply_max)
    frame["demand_bar_pct"] = frame["project_demand"].map(lambda value: round(value / demand_max * 100, 1) if demand_max else 0)
    frame["supply_bar_pct"] = frame["supply"].map(lambda value: round(value / supply_max * 100, 1) if supply_max else 0)
    frame["comparison_demand_pct"] = frame["project_demand"].map(lambda value: round(value / shared_max * 100, 1) if shared_max else 0)
    frame["comparison_supply_pct"] = frame["supply"].map(lambda value: round(value / shared_max * 100, 1) if shared_max else 0)
    frame["high_demand_flag"] = frame["project_demand"].map(lambda value: value >= demand_threshold and value > 0)
    frame["limited_supply_flag"] = frame["gap"] > 0
    common = frame[frame["supply"] > 0].sort_values(["supply", "skill"], ascending=[False, True]).head(limit).to_dict("records")
    demanded = frame[frame["project_demand"] > 0].sort_values(["project_demand", "skill"], ascending=[False, True]).head(limit).to_dict("records")
    gaps = frame[frame["gap"] > 0].sort_values(["gap", "gap_ratio", "skill"], ascending=[False, False, True]).head(limit).to_dict("records")
    high_demand = frame[frame["high_demand_flag"]].sort_values(["project_demand", "skill"], ascending=[False, True]).head(limit).to_dict("records")
    limited_supply = frame[frame["limited_supply_flag"]].sort_values(["gap", "gap_ratio", "skill"], ascending=[False, False, True]).head(limit).to_dict("records")
    balanced = frame[(frame["project_demand"] > 0) & (frame["gap"] == 0) & (~frame["high_demand_flag"])].sort_values(["project_demand", "skill"], ascending=[False, True]).head(limit).to_dict("records")
    return {"common": common, "demanded": demanded, "gaps": gaps, "high_demand": high_demand, "limited_supply": limited_supply, "balanced": balanced, "formula": f"Kebutuhan = jumlah proyek aktif yang meminta skill; pasokan = jumlah pengguna unik yang memilikinya. High Demand = kebutuhan pada atau di atas kuartil ke-75 ({demand_threshold:g}); Limited Supply = kebutuhan > pasokan; Balanced = pasokan ≥ kebutuhan di bawah ambang. Kategori dihitung dari data saat ini."}
