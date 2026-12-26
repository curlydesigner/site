(() => {
    const bar = document.querySelector('.work-filters');
    const work = document.getElementById('portfolio-work');
    if (!bar || !work) return;

    const cards = [...work.querySelectorAll('.portfolio_container > [data-categories]')];
    if (!cards.length) return;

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

    bar.innerHTML = `
        <div class="work-toolbar">
            <div class="work-views" role="group" aria-label="Portfolio view">
                <button type="button" data-view="gallery" aria-pressed="true" aria-controls="portfolio-work">
                    <svg viewBox="0 0 16 16" aria-hidden="true"><rect x="2.5" y="2.5" width="11" height="11" rx="2"/><path d="M8 3v10M3 8h5"/></svg>
                    Gallery
                </button>
                <button type="button" data-view="case-studies" aria-pressed="false" aria-controls="portfolio-work">
                    <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6 4h7M6 8h7M6 12h7M3 4h.1M3 8h.1M3 12h.1"/></svg>
                    Case Studies
                </button>
            </div>
            <div class="work-filter-actions">
                <button class="work-filter-clear" type="button" aria-controls="portfolio-work" hidden>Clear all filters</button>
                <button class="work-filter-toggle" type="button" aria-expanded="false" aria-controls="work-refinements" aria-describedby="work-filter-selection">
                    <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 4h7m3 0h2M2 8h2m3 0h7M2 12h8m3 0h1M9 2v4M4 6v4m6 0v4"/></svg>
                    Filters
                </button>
            </div>
            <span id="work-filter-selection" class="sr-only"></span>
        </div>
        <div id="work-refinements" class="work-refinements" inert>
            <div class="work-filter-fields"></div>
        </div>
        <output class="work-filter-status sr-only" aria-live="polite"></output>
    `;

    const viewButtons = bar.querySelectorAll('[data-view]');
    const toggle = bar.querySelector('.work-filter-toggle');
    const clear = bar.querySelector('.work-filter-clear');
    const panel = bar.querySelector('.work-refinements');
    const fields = bar.querySelector('.work-filter-fields');
    const selection = bar.querySelector('#work-filter-selection');
    const status = bar.querySelector('output');
    const refinements = [
        {label: 'Expertise', reset: 'All Projects', field: 'categories', parameter: 'filter', choices: categories},
        {label: 'Platform', reset: 'All platforms', field: 'platforms', parameter: 'platform', choices: platforms},
        {label: 'Industry', reset: 'All industries', field: 'industries', parameter: 'industry', choices: industries}
    ];

    function dropdown({label, reset, field, parameter, choices}) {
        const wrapper = document.createElement('label');
        const select = document.createElement('select');
        wrapper.textContent = label;
        select.add(new Option(reset, ''));
        for (const [key, text] of Object.entries(choices)) {
            if (key === 'all') continue;
            const count = cards.filter(card => matches(card, field, key)).length;
            const option = new Option(field === 'categories' ? text : text + ' (' + count + ')', key);
            option.disabled = !count;
            select.add(option);
        }
        select.addEventListener('change', () => updateFilter(parameter, select.value));
        wrapper.append(select);
        fields.append(wrapper);
        return select;
    }

    const selects = refinements.map(dropdown);

    function setFiltersOpen(open) {
        toggle.setAttribute('aria-expanded', String(open));
        panel.inert = !open;
    }

    toggle.addEventListener('click', () => setFiltersOpen(panel.inert));
    clear.addEventListener('click', () => {
        toggle.focus();
        updateFilter();
    });
    panel.addEventListener('keydown', event => {
        if (event.key !== 'Escape' || event.defaultPrevented) return;
        setFiltersOpen(false);
        toggle.focus();
    });

    for (const button of viewButtons) {
        button.addEventListener('click', () => {
            if (button.getAttribute('aria-pressed') === 'true') return;
            const url = new URL(location.href);
            if (button.dataset.view === 'gallery') url.searchParams.delete('view');
            else url.searchParams.set('view', button.dataset.view);
            update(url);
        });
    }

    function updateFilter(parameter, value) {
        const url = new URL(location.href);
        for (const refinement of refinements) url.searchParams.delete(refinement.parameter);
        if (value) url.searchParams.set(parameter, value);
        update(url);
    }

    function update(url) {
        if (url.href !== location.href) history.pushState(null, '', url);
        render();
    }

    function render() {
        const params = new URLSearchParams(location.search);
        const view = params.get('view') === 'case-studies' ? 'case-studies' : 'gallery';
        work.dataset.view = view;
        for (const button of viewButtons) {
            button.setAttribute('aria-pressed', String(button.dataset.view === view));
        }

        const filter = params.get('filter');
        const category = Object.hasOwn(categories, filter) ? filter :
            Object.hasOwn(aliases, filter) ? aliases[filter] : '';
        const industry = params.get('industry');
        const platform = params.get('platform') || (filter === 'gaming' ? 'tv-gaming' : '');
        // Older URLs can contain several filters. Use one, favoring Industry, then Platform.
        const index = Object.hasOwn(industries, industry) ? 2 : Object.hasOwn(platforms, platform) ? 1 : 0;
        const key = [category === 'all' ? '' : category, platform, industry][index] || '';
        const {field, label, choices} = refinements[index];

        selects.forEach((select, position) => {
            select.value = position === index ? key : '';
        });
        clear.hidden = !key;
        toggle.classList.toggle('has-selection', Boolean(key));
        selection.textContent = key ? 'Active ' + label.toLowerCase() + ': ' + choices[key] : '';

        let count = 0;
        for (const card of cards) {
            card.hidden = !matches(card, field, key);
            if (!card.hidden) count++;
        }
        status.classList.toggle('sr-only', count > 0);
        const message = count === 0 ? 'No matches. Open Filters to choose another option.' :
            count + (count === 1 ? ' project' : ' projects');
        if (status.textContent !== message) status.textContent = message;
    }

    window.addEventListener('popstate', render);
    render();
    bar.hidden = false;
})();
