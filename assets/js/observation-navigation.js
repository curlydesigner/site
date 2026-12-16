(function () {
    'use strict';

    function initObservationNavigation() {
        var nav = document.querySelector('.observation-section-nav');
        if (!nav) return;

        var toggle = nav.querySelector('.observation-section-nav__toggle');
        var current = nav.querySelector('.observation-section-nav__toggle-current');
        var links = Array.prototype.slice.call(nav.querySelectorAll('.observation-section-nav__list a'));
        var sections = links.map(function (link) {
            return document.getElementById(link.getAttribute('href').slice(1));
        }).filter(Boolean);

        function setActive(id) {
            links.forEach(function (link) {
                var active = link.getAttribute('href') === '#' + id;
                link.classList.toggle('is-active', active);
                if (active) {
                    link.setAttribute('aria-current', 'location');
                    current.textContent = link.textContent.trim();
                } else {
                    link.removeAttribute('aria-current');
                }
            });
        }

        toggle.addEventListener('click', function () {
            var open = nav.classList.toggle('is-open');
            toggle.setAttribute('aria-expanded', String(open));
        });

        links.forEach(function (link) {
            link.addEventListener('click', function (event) {
                var target = document.getElementById(link.getAttribute('href').slice(1));
                if (!target) return;
                event.preventDefault();
                window.history.replaceState(null, '', link.getAttribute('href'));
                setActive(target.id);
                nav.classList.remove('is-open');
                toggle.setAttribute('aria-expanded', 'false');
                target.scrollIntoView({
                    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
                    block: 'start'
                });
            });
        });

        var ticking = false;
        function updateActiveSection() {
            var offset = window.matchMedia('(max-width: 767px)').matches ? 170 : 150;
            var active = sections[0];
            sections.forEach(function (section) {
                if (section.getBoundingClientRect().top <= offset) active = section;
            });
            if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) {
                active = sections[sections.length - 1];
            }
            if (active) setActive(active.id);
            ticking = false;
        }

        window.addEventListener('scroll', function () {
            if (ticking) return;
            ticking = true;
            window.requestAnimationFrame(updateActiveSection);
        }, { passive: true });
        window.addEventListener('resize', updateActiveSection);
        updateActiveSection();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initObservationNavigation);
    } else {
        initObservationNavigation();
    }
}());
