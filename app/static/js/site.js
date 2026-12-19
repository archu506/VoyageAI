/* VoyageAI — small interaction layer. No dependencies. */
(function () {
    'use strict';

    var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

    /* Navbar shrink + scroll progress line */
    var nav = document.querySelector('.navbar-custom');
    var progress = document.querySelector('.scroll-progress');
    var ticking = false;

    function onScroll() {
        var y = window.scrollY || window.pageYOffset;
        if (nav) nav.classList.toggle('is-scrolled', y > 12);
        if (progress) {
            var max = document.documentElement.scrollHeight - window.innerHeight;
            progress.style.transform = 'scaleX(' + (max > 0 ? Math.min(y / max, 1) : 0) + ')';
        }
        ticking = false;
    }
    window.addEventListener('scroll', function () {
        if (!ticking) { window.requestAnimationFrame(onScroll); ticking = true; }
    }, { passive: true });
    onScroll();

    /* Stagger children of [data-reveal-group] */
    document.querySelectorAll('[data-reveal-group]').forEach(function (group) {
        var step = parseFloat(group.getAttribute('data-reveal-group')) || 0.08;
        Array.prototype.forEach.call(group.children, function (child, i) {
            if (!child.hasAttribute('data-reveal')) child.setAttribute('data-reveal', '');
            child.style.setProperty('--reveal-delay', (i * step).toFixed(2) + 's');
        });
    });

    /* Reveal on scroll */
    var revealEls = document.querySelectorAll('[data-reveal]');
    if (reduceMotion || !('IntersectionObserver' in window)) {
        revealEls.forEach(function (el) { el.classList.add('is-visible'); });
    } else {
        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    io.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
        revealEls.forEach(function (el) { io.observe(el); });
    }

    /* Count up real numbers: <span data-count="23">23</span> */
    function countUp(el) {
        var target = parseFloat(el.getAttribute('data-count'));
        if (isNaN(target)) return;
        var decimals = (el.getAttribute('data-count').split('.')[1] || '').length;
        var start = null;
        var duration = 1400;
        function frame(ts) {
            if (!start) start = ts;
            var p = Math.min((ts - start) / duration, 1);
            var eased = 1 - Math.pow(1 - p, 3);
            el.textContent = (target * eased).toFixed(decimals);
            if (p < 1) window.requestAnimationFrame(frame);
        }
        window.requestAnimationFrame(frame);
    }
    var counters = document.querySelectorAll('[data-count]');
    if (!reduceMotion && 'IntersectionObserver' in window) {
        var co = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) { countUp(entry.target); co.unobserve(entry.target); }
            });
        }, { threshold: 0.6 });
        counters.forEach(function (el) { el.textContent = '0'; co.observe(el); });
    }

    /* Gentle 3D tilt toward the cursor */
    if (finePointer && !reduceMotion) {
        document.querySelectorAll('[data-tilt]').forEach(function (card) {
            var max = parseFloat(card.getAttribute('data-tilt')) || 4;
            card.addEventListener('mousemove', function (e) {
                var r = card.getBoundingClientRect();
                var x = (e.clientX - r.left) / r.width - 0.5;
                var y = (e.clientY - r.top) / r.height - 0.5;
                card.style.transform = 'perspective(900px) rotateX(' + (-y * max).toFixed(2) +
                    'deg) rotateY(' + (x * max).toFixed(2) + 'deg) translateY(-4px)';
            });
            card.addEventListener('mouseleave', function () { card.style.transform = ''; });
        });
    }

    /* Fade images in once loaded */
    document.querySelectorAll('img.fade-img').forEach(function (img) {
        function done() { img.classList.add('is-loaded'); }
        if (img.complete && img.naturalWidth) done();
        else { img.addEventListener('load', done); img.addEventListener('error', done); }
    });
    // Safety net: never leave an image hidden if a load event was missed
    window.addEventListener('load', function () {
        setTimeout(function () {
            document.querySelectorAll('img.fade-img:not(.is-loaded)').forEach(function (img) {
                if (img.complete) img.classList.add('is-loaded');
            });
        }, 1500);
    });

    /* Subtle parallax for elements with data-parallax="0.15" */
    var parallaxEls = document.querySelectorAll('[data-parallax]');
    if (parallaxEls.length && !reduceMotion) {
        var pTick = false;
        function parallax() {
            parallaxEls.forEach(function (el) {
                var speed = parseFloat(el.getAttribute('data-parallax')) || 0.1;
                var rect = el.parentElement.getBoundingClientRect();
                var offset = rect.top + rect.height / 2 - window.innerHeight / 2;
                var limit = rect.height * 0.07;
                var shift = Math.max(-limit, Math.min(limit, offset * -speed));
                el.style.transform = 'translate3d(0,' + shift.toFixed(1) + 'px,0)';
            });
            pTick = false;
        }
        window.addEventListener('scroll', function () {
            if (!pTick) { window.requestAnimationFrame(parallax); pTick = true; }
        }, { passive: true });
        parallax();
    }
})();
