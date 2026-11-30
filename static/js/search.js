(function () {
    const input = document.getElementById('site-search');
    const dropdown = document.getElementById('search-suggestions');
    if (!input || !dropdown) return;

    let timer = null;
    let activeController = null;

    function hide() {
        dropdown.classList.add('d-none');
        dropdown.replaceChildren();
    }

    function showMessage(message) {
        const item = document.createElement('div');
        item.className = 'list-group-item small text-muted';
        item.textContent = message;
        dropdown.replaceChildren(item);
        dropdown.classList.remove('d-none');
    }

    function render(results) {
        dropdown.replaceChildren();
        if (!results.length) return showMessage('Ничего не найдено');

        results.forEach(function (result) {
            const link = document.createElement('a');
            link.className = 'list-group-item list-group-item-action';
            link.href = result.url;
            const title = document.createElement('span');
            title.className = 'search-suggestion-title';
            title.textContent = result.title;
            const excerpt = document.createElement('span');
            excerpt.className = 'search-suggestion-excerpt';
            excerpt.textContent = result.excerpt;
            link.append(title, excerpt);
            dropdown.append(link);
        });
        dropdown.classList.remove('d-none');
    }

    input.addEventListener('input', function () {
        const query = input.value.trim();
        window.clearTimeout(timer);
        if (activeController) activeController.abort();
        if (query.length < 2) return hide();

        timer = window.setTimeout(async function () {
            activeController = new AbortController();
            try {
                const response = await fetch('/search/suggestions/?q=' + encodeURIComponent(query), {
                    headers: {'X-Requested-With': 'XMLHttpRequest'},
                    signal: activeController.signal
                });
                if (!response.ok) throw new Error('Search failed');
                const data = await response.json();
                if (input.value.trim() === query) render(data.results || []);
            } catch (error) {
                if (error.name !== 'AbortError') hide();
            }
        }, 300);
    });

    input.form.addEventListener('submit', function (event) {
        event.preventDefault();
        const firstSuggestion = dropdown.querySelector('a[href]');
        if (firstSuggestion) window.location.href = firstSuggestion.href;
    });

    document.addEventListener('click', function (event) {
        if (!event.target.closest('.header-search')) hide();
    });
    input.addEventListener('focus', function () {
        if (dropdown.childElementCount) dropdown.classList.remove('d-none');
    });
    input.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') hide();
    });
})();
