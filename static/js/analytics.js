(() => {
  const charts = [
    ["skill-gap-chart", "skill-gap-data"],
    ["category-chart", "category-data"],
    ["proficiency-chart", "proficiency-data"],
    ["activity-chart", "activity-data"],
    ["interest-chart", "interest-data"],
    ["cluster-chart", "cluster-data"],
    ["admin-user-growth-chart", "admin-user-growth-data"],
    ["admin-role-chart", "admin-role-data"],
    ["admin-project-status-chart", "admin-project-status-data"],
    ["admin-opportunity-category-chart", "admin-opportunity-category-data"],
    ["admin-top-skills-chart", "admin-top-skills-data"],
    ["admin-community-activity-chart", "admin-community-activity-data"],
  ];
  for (const [elementId, dataId] of charts) {
    const element = document.getElementById(elementId);
    const source = document.getElementById(dataId);
    if (!element || !source || !window.Plotly) continue;
    try {
      const figure = JSON.parse(source.textContent);
      window.Plotly.newPlot(element, figure.data, figure.layout, { responsive: true, displayModeBar: false });
    } catch {
      element.textContent = "Visualisasi tidak dapat dimuat.";
    }
  }
})();
