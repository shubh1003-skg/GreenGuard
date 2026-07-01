/* ===================================================================
   GreenGuard — Admin Heatmap Logic
=================================================================== */

document.addEventListener('DOMContentLoaded', async () => {
  try {
    const response = await fetch('/admin/api/heatmap-data');
    const points = await response.json();

    if (!points.length) {
      document.getElementById('mapFullView').innerHTML =
        '<div class="empty-state"><div class="icon">🗺️</div><p>No complaint locations to display yet.</p></div>';
      return;
    }

    const map = initDisplayMap('mapFullView', points);

    if (map && typeof L.heatLayer === 'function') {
      const heatPoints = points.map((p) => [p.lat, p.lng, priorityWeight(p.priority)]);
      L.heatLayer(heatPoints, { radius: 30, blur: 25, maxZoom: 17 }).addTo(map);
    }
  } catch (err) {
    console.error('Failed to load heatmap data:', err);
  }
});

function priorityWeight(priority) {
  if (priority === 'High') return 1.0;
  if (priority === 'Medium') return 0.6;
  return 0.3;
}
