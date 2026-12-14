def navigation_counts(request):
    route_name = getattr(getattr(request, "resolver_match", None), "url_name", None)
    route_groups = {
        "home": {"home"},
        "community": {"community-feed", "post-create", "post-detail", "post-edit", "post-delete", "comment-create", "post-react"},
        "people": {"people-search", "public-profile"},
        "opportunities": {"opportunity-list", "opportunity-detail", "opportunity-create", "opportunity-edit", "opportunity-delete", "saved-opportunities", "my-applications", "application-withdraw", "manage-applications"},
        "projects": {"project-list", "project-detail", "project-create", "project-edit", "project-delete", "project-requests", "task-add", "task-status", "member-remove", "team-matching"},
        "teams": {"my-teams"},
        "messages": {"inbox", "conversation-detail", "message-start", "group-conversation-create"},
        "recommendations": {"recommendations"},
        "analytics": {"analytics-dashboard", "analytics-run-clustering", "analytics-export-skills"},
        "data_engineering": {"data-engineering-dashboard", "data-imports", "data-import-confirm", "data-pipeline-run", "data-export-skills"},
        "profile": {"profile", "profile-edit", "portfolio-add", "portfolio-edit", "portfolio-delete", "achievement-add"},
        "user_management": {"user-management", "user-management-detail", "user-management-edit"},
    }
    unread_count = 0
    if request.user.is_authenticated:
        unread_count = request.user.notifications.filter(read_at__isnull=True).count()
    active_nav = {key: route_name in names for key, names in route_groups.items()}
    active_nav["admin_settings"] = getattr(getattr(request, "resolver_match", None), "namespace", "") == "admin"
    return {"unread_notifications_count": unread_count, "active_nav": active_nav}
