/* ==============================================================================
   Lumina LMS — Shared UI Interactions & Animations
   Respects prefers-reduced-motion accessibility settings.
   ============================================================================== */
(function () {
  'use strict';

  const prefersReducedMotion = window.matchMedia(
    '(prefers-reduced-motion: reduce)'
  ).matches;

  /* --------------------------------------------------------------------------
     Toast Notifications (window.LuminaToast)
     -------------------------------------------------------------------------- */
  function getToastContainer() {
    let container = document.getElementById('lumina-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'lumina-toast-container';
      container.className =
        'fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none px-4 sm:px-0';
      container.setAttribute('aria-live', 'polite');
      document.body.appendChild(container);
    }
    return container;
  }

  function dismissToast(el) {
    if (!el || el.dataset.dismissing) return;
    el.dataset.dismissing = 'true';
    if (prefersReducedMotion) {
      el.remove();
      return;
    }
    el.classList.add('is-leaving');
    window.setTimeout(() => el.remove(), 200);
  }

  function showToast(message, type = 'success', duration = 4500) {
    const container = getToastContainer();
    const icons = {
      success: { name: 'check_circle', color: 'text-accent-teal' },
      error: { name: 'error', color: 'text-red-400' },
      warning: { name: 'warning', color: 'text-amber-300' },
      info: { name: 'info', color: 'text-primary-blue' },
    };
    const meta = icons[type] || icons.info;

    const toast = document.createElement('div');
    toast.className =
      'lumina-toast pointer-events-auto flex items-center gap-3 px-4 py-3 rounded-md bg-primary-navy text-white shadow-lg border border-white/10';
    toast.setAttribute('role', 'status');

    const iconEl = document.createElement('span');
    iconEl.className = `material-symbols-outlined text-[20px] shrink-0 ${meta.color}`;
    iconEl.setAttribute('aria-hidden', 'true');
    iconEl.textContent = meta.name;

    const textEl = document.createElement('span');
    textEl.className = 'font-label text-label-md flex-1';
    textEl.textContent = message;

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className =
      'text-white/70 hover:text-white transition-colors rounded focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-blue';
    closeBtn.setAttribute('aria-label', 'Dismiss notification');
    closeBtn.innerHTML =
      '<span class="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>';
    closeBtn.addEventListener('click', () => dismissToast(toast));

    toast.append(iconEl, textEl, closeBtn);
    container.appendChild(toast);

    if (duration > 0) {
      window.setTimeout(() => dismissToast(toast), duration);
    }
    return toast;
  }

  window.LuminaToast = { show: showToast, dismiss: dismissToast };

  /* --------------------------------------------------------------------------
     Mobile Public Navigation Drawer
     -------------------------------------------------------------------------- */
  function initMobileNav() {
    const btn = document.getElementById('mobile-nav-btn');
    const panel = document.getElementById('mobile-nav-panel');
    if (!btn || !panel) return;

    btn.addEventListener('click', () => {
      const isHidden = panel.classList.contains('hidden');
      panel.classList.toggle('hidden', !isHidden);
      btn.setAttribute('aria-expanded', String(isHidden));
      const icon = btn.querySelector('.material-symbols-outlined');
      if (icon) icon.textContent = isHidden ? 'close' : 'menu';
    });
  }

  /* --------------------------------------------------------------------------
     Dashboard Responsive Sidebar Drawer
     -------------------------------------------------------------------------- */
  function initSidebarDrawer() {
    const sidebar = document.getElementById('dashboard-sidebar');
    const overlay = document.getElementById('sidebar-overlay');
    if (!sidebar) return;

    const openSidebar = () => {
      sidebar.classList.remove('-translate-x-full');
      if (overlay) overlay.classList.remove('hidden');
      document.body.classList.add('overflow-hidden', 'lg:overflow-auto');
    };
    const closeSidebar = () => {
      sidebar.classList.add('-translate-x-full');
      if (overlay) overlay.classList.add('hidden');
      document.body.classList.remove('overflow-hidden', 'lg:overflow-auto');
    };

    document.querySelectorAll('[data-sidebar-open]').forEach((el) => {
      el.addEventListener('click', openSidebar);
    });
    document.querySelectorAll('[data-sidebar-close]').forEach((el) => {
      el.addEventListener('click', closeSidebar);
    });
    if (overlay) overlay.addEventListener('click', closeSidebar);
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeSidebar();
    });
  }

  /* --------------------------------------------------------------------------
     Scroll-Reveal Section Animations (IntersectionObserver)
     -------------------------------------------------------------------------- */
  function initScrollReveal() {
    const items = document.querySelectorAll('[data-reveal]');
    if (!items.length) return;

    if (prefersReducedMotion || !('IntersectionObserver' in window)) {
      items.forEach((el) => el.classList.add('is-visible'));
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: '0px 0px -24px 0px' }
    );
    items.forEach((el) => observer.observe(el));
  }

  /* --------------------------------------------------------------------------
     Animated Statistics Counters (requestAnimationFrame)
     -------------------------------------------------------------------------- */
  function animateCounter(el) {
    const target = parseFloat(el.dataset.counter || '0');
    const suffix = el.dataset.counterSuffix || '';
    const prefix = el.dataset.counterPrefix || '';
    const decimals = parseInt(el.dataset.counterDecimals || '0', 10);

    if (isNaN(target)) return;
    if (prefersReducedMotion || target === 0) {
      el.textContent = prefix + target.toFixed(decimals) + suffix;
      return;
    }

    const duration = 900;
    const startTime = performance.now();
    function tick(now) {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Ease out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = target * eased;
      el.textContent = prefix + current.toFixed(decimals) + suffix;
      if (progress < 1) {
        window.requestAnimationFrame(tick);
      } else {
        el.textContent = prefix + target.toFixed(decimals) + suffix;
      }
    }
    window.requestAnimationFrame(tick);
  }

  function initCounters() {
    const counters = document.querySelectorAll('[data-counter]');
    if (!counters.length) return;

    if (!('IntersectionObserver' in window) || prefersReducedMotion) {
      counters.forEach(animateCounter);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            animateCounter(entry.target);
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.3 }
    );
    counters.forEach((el) => observer.observe(el));
  }

  /* --------------------------------------------------------------------------
     Animated Progress Bars
     -------------------------------------------------------------------------- */
  function initProgressBars() {
    document.querySelectorAll('[data-progress-width]').forEach((bar) => {
      const width = bar.dataset.progressWidth || '0';
      if (prefersReducedMotion) {
        bar.style.width = `${width}%`;
      } else {
        window.requestAnimationFrame(() => {
          bar.style.width = `${width}%`;
        });
      }
    });
  }

  /* --------------------------------------------------------------------------
     Modals & Dropdowns
     -------------------------------------------------------------------------- */
  function initModals() {
    const closeAll = () => {
      document.querySelectorAll('[data-modal]').forEach((m) => {
        m.classList.add('hidden');
        m.classList.remove('flex');
      });
    };

    document.querySelectorAll('[data-modal-open]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const target = document.getElementById(btn.dataset.modalOpen);
        if (target) {
          target.classList.remove('hidden');
          target.classList.add('flex');
        }
      });
    });

    document.querySelectorAll('[data-modal-close]').forEach((btn) => {
      btn.addEventListener('click', closeAll);
    });

    document.querySelectorAll('[data-modal]').forEach((modal) => {
      modal.addEventListener('click', (e) => {
        if (e.target === modal) closeAll();
      });
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeAll();
    });
  }

  function initDropdowns() {
    const closeAll = () => {
      document.querySelectorAll('[data-dropdown-menu]').forEach((menu) => {
        menu.classList.add('hidden');
      });
    };

    document.querySelectorAll('[data-dropdown-toggle]').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const menu = document.getElementById(btn.dataset.dropdownToggle);
        if (!menu) return;
        const willOpen = menu.classList.contains('hidden');
        closeAll();
        menu.classList.toggle('hidden', !willOpen);
      });
    });

    document.addEventListener('click', closeAll);
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeAll();
    });
  }

  /* --------------------------------------------------------------------------
     Server-Rendered Django Messages -> Toasts
     -------------------------------------------------------------------------- */
  function initServerToasts() {
    document.querySelectorAll('.lumina-server-toast').forEach((el) => {
      const dismissBtn = el.querySelector('[data-toast-dismiss]');
      if (dismissBtn) {
        dismissBtn.addEventListener('click', () => dismissToast(el));
      }
      window.setTimeout(() => dismissToast(el), 5000);
    });
  }

  /* --------------------------------------------------------------------------
     Course Catalog Auto-Submit Filter Dropdown (Progressive Enhancement)
     -------------------------------------------------------------------------- */
  function initCatalogControls() {
    const levelSelect = document.getElementById('level-filter');
    if (levelSelect && levelSelect.form) {
      levelSelect.addEventListener('change', () => levelSelect.form.submit());
    }
  }

  /* --------------------------------------------------------------------------
     Password Visibility Toggle & Strength Meter (Stage 3 Auth / Profile)
     -------------------------------------------------------------------------- */
  function initPasswordToggles() {
    document.querySelectorAll('[data-pw-toggle]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const input = document.getElementById(btn.dataset.pwToggle);
        if (!input) return;
        const show = input.type === 'password';
        input.type = show ? 'text' : 'password';
        btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
        btn.setAttribute('aria-pressed', String(show));
        const icon = btn.querySelector('.material-symbols-outlined');
        if (icon) icon.textContent = show ? 'visibility_off' : 'visibility';
      });
    });
  }

  function initPasswordStrength() {
    document.querySelectorAll('[data-pw-strength]').forEach((input) => {
      const bar = document.getElementById(input.dataset.pwStrength);
      const label = document.getElementById(`${input.dataset.pwStrength}-label`);
      if (!bar) return;

      input.addEventListener('input', () => {
        const v = input.value || '';
        let score = 0;
        if (v.length >= 8) score += 1;
        if (/[A-Z]/.test(v) && /[a-z]/.test(v)) score += 1;
        if (/\d/.test(v)) score += 1;
        if (/[^A-Za-z0-9]/.test(v) && v.length >= 10) score += 1;

        const levels = [
          { w: '0%', cls: 'bg-light-outline', text: '' },
          { w: '25%', cls: 'bg-red-500', text: 'Weak' },
          { w: '50%', cls: 'bg-amber-500', text: 'Fair' },
          { w: '75%', cls: 'bg-primary-blue', text: 'Good' },
          { w: '100%', cls: 'bg-accent-teal', text: 'Strong' },
        ];
        const meta = v.length === 0 ? levels[0] : levels[Math.max(1, score)];
        bar.style.width = meta.w;
        bar.className = `lumina-strength-bar ${meta.cls}`;
        if (label) label.textContent = meta.text;
      });
    });
  }

  /* --------------------------------------------------------------------------
     Form Submit Loading State (prevents double submits)
     -------------------------------------------------------------------------- */
  function initSubmitLoading() {
    document.querySelectorAll('form[data-loading-form]').forEach((form) => {
      form.addEventListener('submit', () => {
        const btn = form.querySelector('button[type="submit"]');
        if (!btn || btn.dataset.submitting === 'true') return;
        btn.dataset.submitting = 'true';
        const label = btn.dataset.loadingText || 'Processing...';
        btn.classList.add('opacity-90', 'cursor-wait');
        btn.innerHTML = `<span class="lumina-spinner" aria-hidden="true"></span><span>${label}</span>`;
      });
    });
  }

  /* --------------------------------------------------------------------------
     Interactive Single-Choice MCQ Quiz Runner & Countdown Timer (Stage 5)
     -------------------------------------------------------------------------- */
  function initQuizRunner() {
    const runner = document.getElementById('lumina-quiz-runner');
    if (!runner) return;

    const panels = Array.from(runner.querySelectorAll('.quiz-question-panel'));
    const navPills = Array.from(runner.querySelectorAll('[data-q-jump]'));
    const prevBtn = document.getElementById('quiz-prev-btn');
    const nextBtn = document.getElementById('quiz-next-btn');
    const openSubmitBtn = document.getElementById('quiz-open-submit-btn');
    const progressBar = document.getElementById('quiz-progress-bar');
    const answeredLabel = document.getElementById('quiz-answered-count');
    const modalSummary = document.getElementById('quiz-submit-summary');
    const total = panels.length;
    let currentIndex = 0;

    function isPanelAnswered(panel) {
      return Boolean(panel.querySelector('input[type="radio"]:checked'));
    }

    function updateStatus() {
      let answered = 0;
      panels.forEach((panel, idx) => {
        const hasAns = isPanelAnswered(panel);
        if (hasAns) answered += 1;
        const pill = navPills[idx];
        if (pill) {
          pill.classList.toggle('is-answered', hasAns && idx !== currentIndex);
          pill.classList.toggle('is-current', idx === currentIndex);
        }
      });

      if (answeredLabel) answeredLabel.textContent = `${answered} / ${total} answered`;
      if (progressBar) {
        const pct = total > 0 ? Math.round((answered / total) * 100) : 0;
        progressBar.style.width = `${pct}%`;
      }
      if (modalSummary) {
        const remaining = total - answered;
        modalSummary.textContent =
          remaining === 0
            ? `You have answered all ${total} question${total === 1 ? '' : 's'}. Ready to submit?`
            : `You have answered ${answered} of ${total} question${total === 1 ? '' : 's'} (${remaining} unanswered). Unanswered questions earn 0 points.`;
      }
    }

    function showQuestion(index) {
      if (index < 0 || index >= total) return;
      currentIndex = index;
      panels.forEach((panel, idx) => {
        panel.classList.toggle('is-active', idx === currentIndex);
      });
      if (prevBtn) prevBtn.disabled = currentIndex === 0;
      if (nextBtn) nextBtn.classList.toggle('hidden', currentIndex === total - 1);
      if (openSubmitBtn) {
        openSubmitBtn.classList.toggle('hidden', false);
      }
      updateStatus();
    }

    if (prevBtn) {
      prevBtn.addEventListener('click', () => showQuestion(currentIndex - 1));
    }
    if (nextBtn) {
      nextBtn.addEventListener('click', () => showQuestion(currentIndex + 1));
    }
    navPills.forEach((pill) => {
      pill.addEventListener('click', () => {
        const idx = parseInt(pill.dataset.qJump, 10);
        if (!isNaN(idx)) showQuestion(idx);
      });
    });

    runner.querySelectorAll('input[type="radio"]').forEach((radio) => {
      radio.addEventListener('change', updateStatus);
    });

    showQuestion(0);

    // Server-anchored countdown timer (only rendered if quiz.time_limit_minutes is set)
    const timerEl = document.getElementById('quiz-countdown-timer');
    if (timerEl) {
      let remaining = parseInt(timerEl.dataset.remainingSeconds || '0', 10);
      const display = document.getElementById('quiz-timer-display');
      const form = document.getElementById('quiz-submit-form');
      const fmt = (sec) => {
        const s = Math.max(0, sec);
        const m = Math.floor(s / 60);
        const r = s % 60;
        return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
      };

      const render = () => {
        if (display) display.textContent = fmt(remaining);
        if (remaining <= 60) timerEl.classList.add('timer-warning');
      };
      render();

      const interval = window.setInterval(() => {
        remaining -= 1;
        render();
        if (remaining <= 0) {
          window.clearInterval(interval);
          if (window.LuminaToast) {
            window.LuminaToast.show('Time is up! Submitting your quiz answers...', 'warning', 4000);
          }
          if (form && form.dataset.autoSubmitted !== 'true') {
            form.dataset.autoSubmitted = 'true';
            form.submit();
          }
        }
      }, 1000);
    }
  }

  /* --------------------------------------------------------------------------
     Animated Vertical Performance Bar Charts (Stage 6 Instructor Portal)
     -------------------------------------------------------------------------- */
  function initBarCharts() {
    const bars = document.querySelectorAll('[data-bar-height]');
    if (!bars.length) return;
    const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const activate = (el) => {
      const target = Math.max(0, Math.min(100, parseFloat(el.dataset.barHeight || '0')));
      el.style.height = `${target}%`;
    };

    if (reduced || !('IntersectionObserver' in window)) {
      bars.forEach(activate);
      return;
    }

    const obs = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            activate(entry.target);
            obs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    bars.forEach((bar) => obs.observe(bar));
  }

  document.addEventListener('DOMContentLoaded', () => {
    initMobileNav();
    initSidebarDrawer();
    initScrollReveal();
    initCounters();
    initProgressBars();
    initModals();
    initDropdowns();
    initServerToasts();
    initCatalogControls();
    initPasswordToggles();
    initPasswordStrength();
    initSubmitLoading();
    initQuizRunner();
    initBarCharts();
  });
})();
