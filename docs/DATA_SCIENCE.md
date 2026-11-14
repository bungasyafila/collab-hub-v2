# Data Science

Every service reads live records via Django ORM. Empty or undersized datasets produce explicit unavailable/insufficient states; seed data is synthetic and visibly marked.

## Implemented baselines

- **EDA/analytics:** actual counts for users, active opportunities/projects, applications, posts/comments/messages; Plotly charts for skill supply vs. demand, opportunity categories, recorded proficiency, and monthly activity. Date filters apply to dated activity.
- **Skill gap:** counts user skill supply against active opportunity and project requirements. `gap = max(0, demand - supply)` and `gap_ratio = gap / demand`; it is a supply indicator, not a user success probability.
- **Opportunity recommendations:** TF-IDF (unigrams/bigrams) and cosine similarity over user field/interests/skills and opportunity content, combined with 65% required-skill coverage and 35% content similarity. Closed/expired opportunities and already applied opportunities are filtered. Reasons include matching/missing skills.
- **Collaborator recommendations:** 60% candidate skills not already represented in the user's profile, 40% TF-IDF context similarity. Candidates must have visible, available profiles and relevant profile data.
- **Team matching:** greedy complementary coverage selection against required project skills, excluding existing members and pending applicants; no automatic project membership is created.
- **Clustering:** skill/proficiency vectors, StandardScaler, K-Means, silhouette-based selection/profile summary, anonymized PCA 2D scatter, and stored ModelRun. The population consists of visible student profiles. Insufficient samples return a status without fabricated clusters.
- **Evaluation:** Precision@K, Recall@K and NDCG@K use explicit relevant/not-relevant feedback after a minimum sample threshold. Clicks/saves/applications are not treated as ground truth.

Feature versions, parameters, status and available metrics are recorded in ModelRun. Similarity scores are relative ranking scores, not probabilities. Project recommendations as a separate ranked view and full offline leakage-controlled benchmark remain future work.
