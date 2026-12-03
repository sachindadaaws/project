document.addEventListener('DOMContentLoaded', function () {
  const navbar = document.querySelector('.navbar');
  const progressBar = document.querySelector('.scroll-progress');
  const backToTop = document.getElementById('backToTop');
  const counters = document.querySelectorAll('.counter');
  const navLinks = document.querySelectorAll('.nav-link');

  if (navbar) {
    const setNavbarState = () => {
      navbar.classList.toggle('scrolled', window.scrollY > 20);
    };

    setNavbarState();
    window.addEventListener('scroll', setNavbarState, { passive: true });
  }

  if (progressBar) {
    const updateProgress = () => {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      const progress = scrollable > 0 ? (window.scrollY / scrollable) * 100 : 0;
      progressBar.style.width = `${Math.min(progress, 100)}%`;
    };

    updateProgress();
    window.addEventListener('scroll', updateProgress, { passive: true });
  }

  if (backToTop) {
    const toggleBackToTop = () => {
      backToTop.classList.toggle('show', window.scrollY > 540);
    };

    toggleBackToTop();
    backToTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
    window.addEventListener('scroll', toggleBackToTop, { passive: true });
  }

  navLinks.forEach(function (link) {
    const href = link.getAttribute('href');
    if (!href || href === '#' || !href.includes('/')) {
      return;
    }

    const currentPath = window.location.pathname.replace(/\/$/, '');
    const linkPath = new URL(href, window.location.origin).pathname.replace(/\/$/, '');
    if (currentPath === linkPath) {
      link.classList.add('active');
    }
  });

  const animateCounter = (el) => {
    const target = Number(el.dataset.target || 0);
    const duration = 1400;
    const start = performance.now();

    const tick = (time) => {
      const progress = Math.min((time - start) / duration, 1);
      const value = Math.floor(progress * target);
      el.textContent = value.toLocaleString();

      if (progress < 1) {
        requestAnimationFrame(tick);
      } else {
        el.textContent = target.toLocaleString();
      }
    };

    requestAnimationFrame(tick);
  };

  if (typeof IntersectionObserver !== 'undefined') {
    const counterObserver = new IntersectionObserver((entries, observer) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const el = entry.target;
          if (!el.dataset.animated) {
            el.dataset.animated = 'true';
            animateCounter(el);
          }
          observer.unobserve(el);
        }
      });
    }, { threshold: 0.35 });

    counters.forEach((counter) => counterObserver.observe(counter));
  } else {
    counters.forEach((counter) => {
      const target = Number(counter.dataset.target || 0);
      counter.textContent = target.toLocaleString();
    });
  }

  const faqSearch = document.querySelector('[data-faq-search], #faqSearch');
  if (faqSearch) {
    const faqItems = document.querySelectorAll('[data-faq-item], .faq-item');
    faqSearch.addEventListener('input', function () {
      const query = this.value.trim().toLowerCase();

      faqItems.forEach((item) => {
        const text = item.textContent.toLowerCase();
        const match = !query || text.includes(query);
        item.style.display = match ? '' : 'none';
      });
    });
  }

  const galleryImages = document.querySelectorAll('.gallery-card img, .gallery-item img');
  galleryImages.forEach((image) => {
    image.style.cursor = 'pointer';
    image.addEventListener('click', function () {
      const src = this.getAttribute('src');
      if (!src) return;

      const modal = document.getElementById('imagePreviewModal');
      if (!modal) {
        const html = `
          <div class="modal fade" id="imagePreviewModal" tabindex="-1" aria-hidden="true">
            <div class="modal-dialog modal-dialog-centered modal-lg">
              <div class="modal-content border-0 overflow-hidden">
                <div class="modal-body p-0">
                  <img src="" alt="Preview" class="img-fluid w-100" id="imagePreview">
                </div>
              </div>
            </div>
          </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
      }

      const modalEl = document.getElementById('imagePreviewModal');
      const previewImage = document.getElementById('imagePreview');
      previewImage.src = src;
      const bsModal = new bootstrap.Modal(modalEl);
      bsModal.show();
    });
  });

  if (window.AOS) {
    AOS.init({ duration: 700, once: true, easing: 'ease-out-cubic' });
  }
});
