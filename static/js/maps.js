/* ===================================================================
   GreenGuard — Leaflet Map Helpers
   Shared between Report Issue, Maps view, and Admin Heatmap.
=================================================================== */

const GG_DEFAULT_CENTER = [26.8467, 80.9462]; // Lucknow, India — sensible default
const GG_DEFAULT_ZOOM = 12;

/**
 * Initializes a basic pin-drop map. Calling code supplies a callback
 * that receives {lat, lng} whenever the user clicks the map or uses
 * geolocation.
 */
function initPinDropMap(elementId, onLocationSelected, initial) {
  const el = document.getElementById(elementId);
  if (!el || typeof L === 'undefined') return null;

  const center = initial || GG_DEFAULT_CENTER;
  const map = L.map(elementId).setView(center, GG_DEFAULT_ZOOM);

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19,
  }).addTo(map);

  let marker = null;

  function placeMarker(latlng) {
    if (marker) {
      marker.setLatLng(latlng);
    } else {
      marker = L.marker(latlng, { draggable: true }).addTo(map);
      marker.on('dragend', () => {
        const pos = marker.getLatLng();
        onLocationSelected({ lat: pos.lat, lng: pos.lng });
      });
    }
    onLocationSelected({ lat: latlng.lat, lng: latlng.lng });
  }

  map.on('click', (e) => placeMarker(e.latlng));

  return {
    map,
    placeMarker,
    flyTo: (lat, lng, zoom = 15) => {
      map.flyTo([lat, lng], zoom);
      placeMarker({ lat, lng });
    },
  };
}

/**
 * Initializes a read-only display map showing one or more complaint markers.
 */
function initDisplayMap(elementId, points) {
  const el = document.getElementById(elementId);
  if (!el || typeof L === 'undefined') return null;

  const center = points && points.length ? [points[0].lat, points[0].lng] : GG_DEFAULT_CENTER;
  const map = L.map(elementId).setView(center, points && points.length === 1 ? 14 : GG_DEFAULT_ZOOM);

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19,
  }).addTo(map);

  const priorityColors = { Low: '#22C55E', Medium: '#F59E0B', High: '#EF4444' };

  (points || []).forEach((p) => {
    const color = priorityColors[p.priority] || '#3B82F6';
    const marker = L.circleMarker([p.lat, p.lng], {
      radius: 9,
      fillColor: color,
      color: '#0F172A',
      weight: 2,
      fillOpacity: 0.85,
    }).addTo(map);

    marker.bindPopup(
      `<strong>${escapeHtml(p.title || 'Complaint')}</strong><br>${escapeHtml(p.category || '')}<br>` +
      `<span style="color:${color}">${escapeHtml(p.status || '')}</span>`
    );
  });

  return map;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function requestCurrentLocation(onSuccess, onError) {
  if (!navigator.geolocation) {
    onError && onError('Geolocation is not supported by your browser.');
    return;
  }
  navigator.geolocation.getCurrentPosition(
    (position) => {
      onSuccess({ lat: position.coords.latitude, lng: position.coords.longitude });
    },
    (err) => {
      onError && onError('Could not retrieve your location. Please pin it manually.');
    },
    { enableHighAccuracy: true, timeout: 8000 }
  );
}
