/* ===================================================================
   GreenGuard — Admin Analytics Charts
=================================================================== */

const GG_CHART_COLORS = [
  '#22C55E', '#3B82F6', '#F59E0B', '#EF4444', '#A855F7', '#06B6D4', '#EC4899', '#84CC16',
];

function renderCategoryPieChart(canvasId, categoryData) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: categoryData.map((d) => d._id || 'Uncategorized'),
      datasets: [{
        data: categoryData.map((d) => d.count),
        backgroundColor: GG_CHART_COLORS,
        borderColor: '#0F172A',
        borderWidth: 2,
      }],
    },
    options: {
      responsive: true,
      plugins: {
        legend: { position: 'right', labels: { color: '#94A3B8', boxWidth: 14, font: { size: 11 } } },
      },
    },
  });
}

function renderStatusBarChart(canvasId, statusData) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: statusData.map((d) => d._id || 'Unknown'),
      datasets: [{
        label: 'Complaints',
        data: statusData.map((d) => d.count),
        backgroundColor: 'rgba(59, 130, 246, 0.6)',
        borderColor: '#3B82F6',
        borderWidth: 1,
        borderRadius: 6,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: '#94A3B8' }, grid: { display: false } },
        y: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(255,255,255,0.05)' }, beginAtZero: true },
      },
    },
  });
}

function renderTrendLineChart(canvasId, trendData) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  new Chart(ctx, {
    type: 'line',
    data: {
      labels: trendData.map((d) => d._id),
      datasets: [{
        label: 'Complaints per Day',
        data: trendData.map((d) => d.count),
        borderColor: '#22C55E',
        backgroundColor: 'rgba(34, 197, 94, 0.12)',
        fill: true,
        tension: 0.35,
        pointRadius: 3,
        pointBackgroundColor: '#22C55E',
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: '#94A3B8', maxRotation: 45 }, grid: { display: false } },
        y: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(255,255,255,0.05)' }, beginAtZero: true },
      },
    },
  });
}
