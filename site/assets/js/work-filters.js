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

    function dropdown(label, field, choices, parameter) {
        const select = document.createElement('select');
        select.setAttribute('aria-label', label);
        select.add(new Option(label, ''));
        for (const [key, text] of Object.entries(choices)) {
            const count = cards.filter(card => matches(card, field, key)).length;
            const option = new Option(text + ' (' + count + ')', key);
            option.disabled = !count;
            select.add(option);
        }
        select.onchange = () => update(parameter, select.value);
        row.append(select);
        return select;
    }

    const platform = dropdown('Platform', 'platforms', platforms, 'platform');
    const industry = dropdown('Industry', 'industries', industries, 'industry');
    const links = Object.entries(categories).map(([key, text]) => {
        const link = document.createElement('a');
        link.textContent = text;
        link.dataset.filter = key;
        link.onclick = event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
            event.preventDefault();
            update('filter', key === 'all' ? '' : key);
        };
        bar.append(link);
        return link;
    });
    row.append(status);
    bar.append(row);

    function destination(parameter, value) {
        const url = new URL(location.href);
        for (const name of ['filter', 'platform', 'industry']) url.searchParams.delete(name);
        if (value) url.searchParams.set(parameter, value);
        return url;
    }

    function update(parameter, value) {
        const url = destination(parameter, value);
        if (url.href !== location.href) history.pushState(null, '', url);
        render();
    }

    function render() {
        const params = new URLSearchParams(location.search);
        const filter = params.get('filter');
        const category = Object.hasOwn(categories, filter) ? filter :
            Object.hasOwn(aliases, filter) ? aliases[filter] : 'all';
        const industryKey = params.get('industry');
        const platformKey = params.get('platform') || (filter === 'gaming' ? 'tv-gaming' : '');
        // Older URLs can contain several filters. Use one, favoring Industry, then Platform.
        const [field, key] = Object.hasOwn(industries, industryKey) ? ['industries', industryKey] :
            Object.hasOwn(platforms, platformKey) ? ['platforms', platformKey] :
            ['categories', category === 'all' ? '' : category];
        industry.value = field === 'industries' ? key : '';
        platform.value = field === 'platforms' ? key : '';
        for (const link of links) {
            const categoryKey = link.dataset.filter;
            link.href = destination('filter', categoryKey === 'all' ? '' : categoryKey);
            if (field === 'categories' && categoryKey === category) link.setAttribute('aria-current', 'true');
            else link.removeAttribute('aria-current');
        }
        let count = 0;
        for (const card of cards) {
            const visible = matches(card, field, key);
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
