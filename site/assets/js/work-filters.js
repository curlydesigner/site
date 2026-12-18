(() => {
    const bar = document.querySelector('.work-filters');
    const cards = [...document.querySelectorAll('.portfolio_container > [data-categories]')];
    if (!bar || !cards.length) return;

    const categories = {
        all: 'All Projects',
        'product-design': 'Product Design',
        'enterprise-systems': 'Enterprise Systems',
        'design-systems': 'Design Systems',
        'research-strategy': 'Research & Strategy',
        'data-visualization': 'Data Visualization',
        'brand-business-design': 'Brand & Business Design',
        accessibility: 'Accessibility',
        'spatial-3d-design': 'Spatial & 3D Design'
    };
    const platforms = {
        'web-desktop': 'Web & Desktop',
        'mobile-tablet': 'Mobile & Tablet',
        'tv-gaming': 'TV & Gaming',
        'kiosks-touchscreens': 'Kiosks & Touchscreens',
        'physical-spatial': 'Physical & Spatial'
    };
    const industries = {
        'entertainment-media': 'Entertainment & Media',
        'security-technology': 'Security & Technology',
        'banking-fintech': 'Banking & Fintech',
        'commerce-retail': 'Commerce & Retail',
        'health-wellness': 'Health & Wellness',
        education: 'Education',
        fashion: 'Fashion',
        'architecture-hospitality': 'Architecture & Hospitality'
    };
    const aliases = {
        '3d': 'spatial-3d-design', 'architecture-interiors': 'spatial-3d-design',
        'visual-storytelling': 'brand-business-design', 'brand-strategy': 'brand-business-design',
        research: 'research-strategy', 'ux-research': 'research-strategy'
    };
    const matches = (card, field, key) => !key || card.dataset[field].split(' ').includes(key);
    const row = document.createElement('div');
    row.className = 'work-refinements';
    const status = document.createElement('output');
    status.setAttribute('aria-live', 'polite');

    function dropdown(label, field, choices) {
        const select = document.createElement('select');
        select.setAttribute('aria-label', label);
        select.add(new Option(label, ''));
        for (const [key, text] of Object.entries(choices)) {
            const count = cards.filter(card => matches(card, field, key)).length;
            const option = new Option(text + ' (' + count + ')', key);
            option.disabled = !count;
            select.add(option);
        }
        select.onchange = () => update(active);
        row.append(select);
        return select;
    }

    let active;
    const platform = dropdown('Platform', 'platforms', platforms);
    const industry = dropdown('Industry', 'industries', industries);
    const links = Object.entries(categories).map(([key, text]) => {
        const link = document.createElement('a');
        link.textContent = text;
        link.dataset.filter = key;
        link.onclick = event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
            event.preventDefault();
            if (key === 'all') platform.value = industry.value = '';
            update(key);
        };
        bar.append(link);
        return link;
    });
    row.append(status);
    bar.append(row);

    function destination(key, reset = false) {
        const url = new URL(location.href);
        const values = {filter: key === 'all' ? '' : key,
            platform: reset ? '' : platform.value, industry: reset ? '' : industry.value};
        for (const [name, value] of Object.entries(values)) {
            if (value) url.searchParams.set(name, value);
            else url.searchParams.delete(name);
        }
        return url;
    }

    function update(key) {
        const url = destination(key);
        if (url.href !== location.href) history.pushState(null, '', url);
        render();
    }

    function render() {
        const params = new URLSearchParams(location.search);
        const filter = params.get('filter');
        active = Object.hasOwn(categories, filter) ? filter :
            Object.hasOwn(aliases, filter) ? aliases[filter] : 'all';
        platform.value = params.get('platform') || (filter === 'gaming' ? 'tv-gaming' : '');
        industry.value = params.get('industry') || '';
        for (const select of [platform, industry]) {
            if (!select.value) select.selectedIndex = 0;
        }
        for (const link of links) {
            const key = link.dataset.filter;
            link.href = destination(key, key === 'all');
            if (key === active) link.setAttribute('aria-current', 'true');
            else link.removeAttribute('aria-current');
        }
        let count = 0;
        for (const card of cards) {
            const visible = matches(card, 'categories', active === 'all' ? '' : active)
                && matches(card, 'platforms', platform.value)
                && matches(card, 'industries', industry.value);
            card.style.display = visible ? '' : 'none';
            if (visible) count++;
        }
        status.style.display = count ? 'none' : '';
        status.textContent = count ? ''
            : 'No matches. Choose All Projects to reset.';
    }
    window.addEventListener('popstate', render);
    render();
})();
