(function () {
    var backToTop = document.querySelector('.home-page .cd-top');
    var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

    function updateBackToTop() {
        backToTop.classList.toggle('cd-is-visible', window.scrollY > 300);
    }

    window.addEventListener('scroll', updateBackToTop, { passive: true });
    updateBackToTop();

    if (reducedMotion.matches || !('IntersectionObserver' in window)) return;

    var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            entry.target.classList.add('home-reveal');
            observer.unobserve(entry.target);
        });
    }, { rootMargin: '0px 0px -35px', threshold: 0.12 });

    document.querySelectorAll('.home-heading').forEach(function (section) {
        observer.observe(section);
    });
}());
