/* ===================================================================
   GreenGuard — Report Issue Page Logic
=================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  const uploadZone = document.getElementById('uploadZone');
  const imageInput = document.getElementById('imageInput');
  const preview = document.getElementById('uploadPreview');
  const previewImg = document.getElementById('previewImg');
  const removeImageBtn = document.getElementById('removeImage');

  const aiIdle = document.getElementById('aiIdle');
  const aiLoading = document.getElementById('aiLoading');
  const aiResults = document.getElementById('aiResults');

  let mapHandle = null;

  // ---- Map setup ----
  mapHandle = initPinDropMap('map', ({ lat, lng }) => {
    document.getElementById('lat').value = lat.toFixed(6);
    document.getElementById('lng').value = lng.toFixed(6);
    document.getElementById('coordsDisplay').textContent =
      `Selected location: ${lat.toFixed(6)}, ${lng.toFixed(6)}`;
  });

  document.getElementById('useCurrentLocation')?.addEventListener('click', () => {
    const coordsDisplay = document.getElementById('coordsDisplay');
    coordsDisplay.textContent = 'Locating you...';
    requestCurrentLocation(
      ({ lat, lng }) => mapHandle && mapHandle.flyTo(lat, lng),
      (errMsg) => { coordsDisplay.textContent = errMsg; }
    );
  });

  // ---- Image upload UX ----
  imageInput?.addEventListener('change', () => {
    const file = imageInput.files[0];
    if (!file) return;
    showPreview(file);
    runAiAnalysis(file);
  });

  ['dragover', 'dragleave', 'drop'].forEach((evt) => {
    uploadZone?.addEventListener(evt, (e) => {
      e.preventDefault();
      if (evt === 'dragover') uploadZone.classList.add('is-dragover');
      if (evt === 'dragleave' || evt === 'drop') uploadZone.classList.remove('is-dragover');
    });
  });

  uploadZone?.addEventListener('drop', (e) => {
    const file = e.dataTransfer.files[0];
    if (file) {
      imageInput.files = e.dataTransfer.files;
      showPreview(file);
      runAiAnalysis(file);
    }
  });

  removeImageBtn?.addEventListener('click', () => {
    imageInput.value = '';
    preview.style.display = 'none';
    resetAiState();
  });

  function showPreview(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
      previewImg.src = e.target.result;
      preview.style.display = 'block';
    };
    reader.readAsDataURL(file);
  }

  function resetAiState() {
    aiIdle.style.display = 'block';
    aiLoading.style.display = 'none';
    aiResults.style.display = 'none';
  }

  async function runAiAnalysis(file) {
    aiIdle.style.display = 'none';
    aiResults.style.display = 'none';
    aiLoading.style.display = 'block';

    const formData = new FormData();
    formData.append('image', file);
    formData.append('description', document.getElementById('description').value);

    try {
      const response = await fetch('/dashboard/analyze-image', {
        method: 'POST',
        body: formData,
      });
      const data = await response.json();
      aiLoading.style.display = 'none';

      if (data.error) {
        aiIdle.style.display = 'block';
        aiIdle.innerHTML = `<p style="font-size:0.85rem;color:#F87171;">${escapeHtml(data.error)}</p>`;
        return;
      }

      document.getElementById('aiCategory').textContent = data.detected_category || '—';
      document.getElementById('aiPriority').textContent = data.suggested_priority || '—';
      document.getElementById('aiDescription').textContent = data.generated_description || '—';
      document.getElementById('aiNote').textContent = data.ai_available
        ? (data.confidence_note || '')
        : 'AI analysis unavailable right now — you can still fill in details manually.';

      document.getElementById('ai_detected_category').value = data.detected_category || '';
      document.getElementById('ai_generated_description').value = data.generated_description || '';
      document.getElementById('ai_suggested_priority').value = data.suggested_priority || '';
      document.getElementById('ai_confidence_note').value = data.confidence_note || '';

      aiResults.style.display = 'block';
    } catch (err) {
      aiLoading.style.display = 'none';
      aiIdle.style.display = 'block';
      aiIdle.innerHTML = `<p style="font-size:0.85rem;color:#F87171;">Could not reach AI service. You can still fill in the form manually.</p>`;
    }
  }

  document.getElementById('applyAiSuggestions')?.addEventListener('click', () => {
    const category = document.getElementById('ai_detected_category').value;
    const description = document.getElementById('ai_generated_description').value;
    const priority = document.getElementById('ai_suggested_priority').value;

    if (category) document.getElementById('category').value = category;
    if (description) document.getElementById('description').value = description;
    if (priority) document.getElementById('priority').value = priority;
  });

  // ---- Client-side validation before submit ----
  document.getElementById('reportForm')?.addEventListener('submit', (e) => {
    const lat = document.getElementById('lat').value;
    const lng = document.getElementById('lng').value;
    if (!lat || !lng) {
      e.preventDefault();
      alert('Please pin a location on the map before submitting.');
    }
  });
});

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}
