/* ===================================================================
   GreenGuard — Shared site-wide JavaScript
=================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  initNavbarToggle();
  initFlashAutoDismiss();
  initScrollReveal();
  initNavbarScrollState();
});

/* ---- Mobile navbar toggle ---- */
function initNavbarToggle() {
  const toggle = document.getElementById('navbarToggle');
  const links = document.getElementById('navbarLinks');
  if (!toggle || !links) return;

  toggle.addEventListener('click', () => {
    const isOpen = links.classList.toggle('is-open');
    toggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
  });
}

/* ---- Flash messages auto-dismiss after 5s ---- */
function initFlashAutoDismiss() {
  const container = document.getElementById('flashContainer');
  if (!container) return;

  setTimeout(() => {
    container.style.transition = 'opacity 400ms ease';
    container.style.opacity = '0';
    setTimeout(() => container.remove(), 400);
  }, 5000);
}

/* ---- Scroll-triggered reveal animations ---- */
function initScrollReveal() {
  const elements = document.querySelectorAll('.reveal');
  if (!elements.length) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.15 }
  );

  elements.forEach((el) => observer.observe(el));
}

/* ---- Navbar background state on scroll ---- */
function initNavbarScrollState() {
  const navbar = document.getElementById('mainNavbar');
  if (!navbar) return;

  const onScroll = () => {
    if (window.scrollY > 24) {
      navbar.classList.add('navbar-scrolled');
    } else {
      navbar.classList.remove('navbar-scrolled');
    }
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
}

/* ---- Animated counters (used on landing page stats) ---- */
function animateCounter(el, target, duration = 1800) {
  const start = 0;
  const startTime = performance.now();

  function tick(now) {
    const progress = Math.min((now - startTime) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    const value = Math.floor(start + (target - start) * eased);
    el.textContent = value.toLocaleString();
    if (progress < 1) requestAnimationFrame(tick);
    else el.textContent = target.toLocaleString();
  }

  requestAnimationFrame(tick);
}

window.GreenGuard = window.GreenGuard || {};
window.GreenGuard.animateCounter = animateCounter;
