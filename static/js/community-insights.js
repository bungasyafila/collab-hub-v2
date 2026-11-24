(() => {
  const palette = {
    demand: "#4169e1",
    supply: "#54a982",
    gap: "#e29a42",
    ink: "#292820",
    muted: "#77746a",
    grid: "#e9e4d8",
  };

  function readRows(sourceId) {
    const source = document.getElementById(sourceId);
    return source ? JSON.parse(source.textContent) : [];
  }

  function drawChart(elementId, rows, traces) {
    const element = document.getElementById(elementId);
    if (!element) return;
    if (!window.Plotly) {
      element.textContent = "Grafik tidak dapat dimuat.";
      return;
    }

    const labels = rows.map((row) => row.skill);
    const data = traces.map((trace) => ({
      type: "bar",
      orientation: "h",
      name: trace.name,
      x: rows.map((row) => row[trace.key]),
      y: labels,
      customdata: rows.map((row) => row.skill_id),
      marker: { color: trace.color, line: { color: "#fffdf7", width: 1 } },
      text: rows.map((row) => row[trace.key]),
      textposition: "outside",
      textfont: { size: 11, color: palette.ink },
      cliponaxis: false,
      hovertemplate: `%{y}<br>${trace.name}: %{x}<extra></extra>`,
    }));
    const layout = {
      autosize: true,
      height: Math.max(210, rows.length * (traces.length > 1 ? 32 : 28) + 58),
      margin: { l: 105, r: 28, t: 8, b: 30 },
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: { family: "inherit", color: palette.muted, size: 10 },
      xaxis: {
        rangemode: "tozero",
        gridcolor: palette.grid,
        zeroline: false,
        tickfont: { size: 10 },
        title: { text: "Jumlah", font: { size: 10 } },
      },
      yaxis: { autorange: "reversed", showgrid: false, tickfont: { size: 10, color: palette.ink } },
      barmode: traces.length > 1 ? "group" : "overlay",
      bargap: 0.32,
      bargroupgap: 0.12,
      showlegend: traces.length > 1,
      legend: { orientation: "h", x: 0, y: 1.12, font: { size: 10 } },
      hoverlabel: { bgcolor: "#fffdf7", bordercolor: palette.ink, font: { color: palette.ink, size: 11 } },
    };

    window.Plotly.newPlot(element, data, layout, {
      responsive: true,
      displayModeBar: false,
      scrollZoom: false,
    }).then(() => {
      element.on("plotly_click", (event) => {
        const skillId = event?.points?.[0]?.customdata;
        if (!skillId) return;
        window.location.href = `${element.dataset.route}?skill=${encodeURIComponent(skillId)}`;
      });
      element.on("plotly_hover", () => { element.style.cursor = "pointer"; });
      element.on("plotly_unhover", () => { element.style.cursor = "default"; });
    }).catch(() => {
      element.textContent = "Grafik tidak dapat dimuat.";
    });
  }

  const demanded = readRows("trending-demand-data");
  drawChart("trending-demand-chart", demanded, [
    { name: "Proyek aktif", key: "value", color: palette.demand },
  ]);

  const owned = readRows("trending-owned-data");
  drawChart("trending-owned-chart", owned, [
    { name: "Pengguna", key: "value", color: palette.supply },
  ]);

  const gaps = readRows("trending-gap-data");
  drawChart("trending-gap-chart", gaps, [
    { name: "Permintaan", key: "demand", color: palette.demand },
    { name: "Pasokan", key: "supply", color: palette.supply },
    { name: "Kekurangan", key: "gap", color: palette.gap },
  ]);
})();
