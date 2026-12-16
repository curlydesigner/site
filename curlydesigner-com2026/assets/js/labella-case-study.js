(function () {
    'use strict';

    var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var reveals = Array.prototype.slice.call(document.querySelectorAll('.lb-reveal'));

    if (!reduceMotion && 'IntersectionObserver' in window) {
        document.documentElement.classList.add('lb-motion-ready');
        var revealObserver = new IntersectionObserver(function (entries, observer) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    observer.unobserve(entry.target);
                }
            });
        }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });

        reveals.forEach(function (element) { revealObserver.observe(element); });
    } else {
        reveals.forEach(function (element) { element.classList.add('is-visible'); });
    }

    var jumpLinks = Array.prototype.slice.call(document.querySelectorAll('.lb-jumpnav a[href^="#"]'));
    var jumpTrack = document.querySelector('.lb-jumpnav .lb-shell');
    var sections = jumpLinks.map(function (link) {
        return document.querySelector(link.getAttribute('href'));
    }).filter(Boolean);

    function keepActiveLinkVisible(link) {
        if (!jumpTrack) return;

        var linkStart = link.offsetLeft;
        var linkEnd = linkStart + link.offsetWidth;
        var visibleStart = jumpTrack.scrollLeft;
        var visibleEnd = visibleStart + jumpTrack.clientWidth;
        var targetLeft = null;

        if (linkStart < visibleStart + 16) targetLeft = Math.max(0, linkStart - 16);
        if (linkEnd > visibleEnd - 16) targetLeft = linkEnd - jumpTrack.clientWidth + 16;

        if (targetLeft !== null) {
            jumpTrack.scrollTo({ left: targetLeft, behavior: reduceMotion ? 'auto' : 'smooth' });
        }
    }

    if ('IntersectionObserver' in window && sections.length) {
        var sectionObserver = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                jumpLinks.forEach(function (link) {
                    var active = link.getAttribute('href') === '#' + entry.target.id;
                    link.classList.toggle('is-active', active);
                    if (active) keepActiveLinkVisible(link);
                });
            });
        }, { rootMargin: '-30% 0px -62% 0px', threshold: 0 });

        sections.forEach(function (section) { sectionObserver.observe(section); });
    }
}());
