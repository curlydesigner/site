(function () {
    'use strict';

    var projectDetails = {
        'scotiabank-self-service': {
            title: 'Scotiabank Self-Service Banking',
            type: 'Enterprise systems',
            keywords: ['Product design', 'UX research', 'Design system'],
            description: 'A guided in-branch banking experience.'
        },
        'secusuite': {
            title: 'BlackBerry SecuSuite',
            type: 'Enterprise systems',
            keywords: ['Secure comms', 'Design system', 'UX research'],
            description: 'Clearer workflows for secure communication.'
        },
        'blackberry-secure-communication-ecosystem': {
            title: 'BlackBerry Secure Communication',
            type: 'Enterprise systems',
            keywords: ['Product design', 'Research', 'Information architecture'],
            description: 'One connected ecosystem for secure work.'
        },
        'wbd-hud': {
            title: 'WBD Game HUD',
            type: 'Enterprise systems',
            keywords: ['Game UX', 'Design system', 'Accessibility'],
            description: 'Accessible navigation for complex gameplay.'
        },
        'smart-tv': {
            title: 'Smart TV Interaction Systems',
            type: 'Product experience',
            keywords: ['Interaction', 'Cross-device', 'UX research'],
            description: 'Connected viewing across devices.'
        },
        'colour-accessibility': {
            title: 'BlackBerry Dark & Light Themes',
            type: 'Accessibility',
            keywords: ['Inclusive design', 'Design system', 'UX/UI'],
            description: 'Inclusive contrast for every theme.'
        },
        'bb-brand': {
            title: 'BlackBerry Brand Guidelines',
            type: 'Brand systems',
            keywords: ['Brand', 'Packaging', 'Guidelines'],
            description: 'A consistent identity across touchpoints.'
        },
        'design-guidelines': {
            title: 'Web UI Design System',
            type: 'Enterprise systems',
            keywords: ['Components', 'Guidelines', 'Accessibility'],
            description: 'Scalable patterns for enterprise products.'
        },
        'empty-data': {
            title: 'Empty Data Illustrations',
            type: 'Product experience',
            keywords: ['Illustration', 'Onboarding', 'UX/UI'],
            description: 'Friendly guidance for empty states.'
        },
        'labella-umbrella': {
            title: 'Labella Umbrella Store',
            type: 'Ecommerce',
            keywords: ['Responsive', 'Brand', 'Product UX'],
            description: 'A story-led responsive storefront.'
        },
        'customer-satisfaction-kiosk': {
            title: 'Customer Satisfaction Kiosk',
            type: 'UX research',
            keywords: ['Service design', 'Research', 'Data'],
            description: 'Faster feedback at the point of service.'
        },
        'wizits': {
            title: 'Wizits Mobile Game',
            type: 'Game experience',
            keywords: ['Game UX', 'Illustration', 'Interaction'],
            description: 'Playful interaction for mobile gaming.'
        },
        'tjx-market': {
            title: 'TJX Market App',
            type: 'Product experience',
            keywords: ['Mobile UX', 'Retail', 'Discovery'],
            description: 'Simpler discovery across retail brands.'
        },
        'sharplight': {
            title: 'SharpLight Campaign',
            type: 'Brand experience',
            keywords: ['Campaign', 'Print', 'Art direction'],
            description: 'A polished campaign for beauty services.'
        },
        'bwin': {
            title: 'Bwin Festive Promotion',
            type: 'Game marketing',
            keywords: ['Campaign', 'Game design', 'Illustration'],
            description: 'Seasonal storytelling for game promotion.'
        },
        'power-center': {
            title: 'BlackBerry Power Center',
            type: 'Enterprise systems',
            keywords: ['Interaction', 'Data', 'Information architecture'],
            description: 'Clearer battery insights and controls.'
        },
        'Interior-Illustrations': {
            title: 'Interior Design Illustrations',
            type: 'Visual storytelling',
            keywords: ['3D design', 'Interiors', 'Illustration'],
            description: 'Atmospheric spaces shaped in 3D.'
        },
        '3d-exhibition': {
            title: '3D Exhibition Design',
            type: 'Spatial experience',
            keywords: ['3D design', 'Exhibition', 'Brand'],
            description: 'Spatial storytelling across physical and digital.'
        }
    };

    function slugFromLink(link) {
        return (link.getAttribute('href') || '')
            .replace(/^https?:\/\/[^/]+/, '')
            .replace(/^\//, '')
            .replace(/\/$/, '')
            .replace(/\.html$/, '')
            .split('/')
            .pop();
    }

    function textFrom(element) {
        return element ? element.textContent.replace(/\s+/g, ' ').trim() : '';
    }

    function fallbackDetails(itemInfo) {
        var title = textFrom(itemInfo.querySelector('span')) || 'Portfolio project';
        var keywords = textFrom(itemInfo.querySelector('em'))
            .split(/\s+\/\s+/)
            .map(function (keyword) { return keyword.trim(); })
            .filter(Boolean)
            .slice(0, 3);

        return {
            title: title,
            type: keywords[0] || 'Case study',
            keywords: keywords,
            description: ''
        };
    }

    function appendTextElement(parent, tagName, className, text) {
        var element = document.createElement(tagName);
        element.className = className;
        element.textContent = text;
        parent.appendChild(element);
        return element;
    }

    function formatCard(link) {
        var itemInfo = link.querySelector('.item_info');
        if (!itemInfo || itemInfo.dataset.hoverFormatted === 'true') return;

        if (link.closest('.portfolio-card-hover-scope')) {
            link.parentElement.classList.add('portfolio-page');
        }

        var details = projectDetails[slugFromLink(link)] || fallbackDetails(itemInfo);
        var eyebrow = document.createElement('p');
        var keywords = document.createElement('div');
        var arrow;

        itemInfo.textContent = '';
        itemInfo.dataset.hoverFormatted = 'true';
        itemInfo.classList.add('portfolio-card__content');

        eyebrow.className = 'portfolio-card__eyebrow';
        eyebrow.textContent = details.type;
        itemInfo.appendChild(eyebrow);

        appendTextElement(itemInfo, 'h2', 'portfolio-project-card__title', details.title);

        keywords.className = 'portfolio-card__keywords';
        keywords.setAttribute('aria-label', 'Project keywords');
        details.keywords.slice(0, 3).forEach(function (keyword) {
            appendTextElement(keywords, 'span', 'portfolio-card__pill', keyword);
        });
        itemInfo.appendChild(keywords);

        if (details.description) {
            appendTextElement(itemInfo, 'p', 'portfolio-card__description', details.description);
        }

        arrow = appendTextElement(itemInfo, 'span', 'portfolio-card__arrow', '\u2197');
        arrow.setAttribute('aria-hidden', 'true');
    }

    Array.prototype.slice.call(document.querySelectorAll(
        '.portfolio-page .portfolio_item, .portfolio-card-hover-scope .portfolio_item'
    )).forEach(formatCard);
})();
