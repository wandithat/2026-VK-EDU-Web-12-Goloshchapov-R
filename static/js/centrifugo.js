(function () {
    const target = document.getElementById('realtime-question');
    if (!target || !window.Centrifuge) return;

    const questionId = target.dataset.questionId;
    const isQuestionAuthor = target.dataset.currentUser === target.dataset.questionAuthor;
    const list = document.getElementById('answers-list');
    const countHeading = document.querySelector('[data-answer-count]');
    if (!questionId || !list) return;

    const perPage = 5;

    function updateCount(total) {
        if (countHeading) {
            countHeading.dataset.count = String(total);
            countHeading.textContent = 'Ответы (' + total + ')';
        }
    }

    // Rebuild pagination client-side because a question that initially had <= 5
    // answers has no pagination markup, and realtime updates can cross that limit.
    function updatePagination(total) {
        const pageCount = Math.ceil(total / perPage);
        let nav = document.querySelector('nav.pagination-nav');
        if (pageCount <= 1) {
            if (nav) nav.remove();
            return;
        }
        if (!nav) {
            nav = document.createElement('nav');
            nav.className = 'pagination-nav';
            nav.setAttribute('aria-label', 'Страницы ответов');
            list.insertAdjacentElement('afterend', nav);
        }
        const current = Number(list.dataset.currentPage || '1');
        const pageNumbers = new Set([1, pageCount]);
        for (let p = current - 1; p <= current + 1; p++) {
            if (p >= 1 && p <= pageCount) pageNumbers.add(p);
        }
        const sorted = Array.from(pageNumbers).sort((a, b) => a - b);
        const row = document.createElement('div');
        row.className = 'd-flex align-items-center gap-1 flex-wrap';
        function addLink(page, label, active) {
            if (active) {
                const span = document.createElement('span');
                span.className = 'btn btn-dark';
                span.setAttribute('aria-current', 'page');
                span.textContent = label;
                row.append(span);
            } else {
                const a = document.createElement('a');
                a.className = 'btn btn-light';
                a.href = page === 1 ? window.location.pathname : '?page=' + page;
                a.textContent = label;
                row.append(a);
            }
        }
        if (current > 1) addLink(current - 1, '«', false);
        let previous = 0;
        sorted.forEach((page) => {
            if (previous && page - previous > 1) {
                const ellipsis = document.createElement('span');
                ellipsis.className = 'pagination-ellipsis px-1';
                ellipsis.textContent = '…';
                row.append(ellipsis);
            }
            addLink(page, String(page), page === current);
            previous = page;
        });
        if (current < pageCount) addLink(current + 1, '»', false);
        nav.replaceChildren(row);
    }

    async function connect() {
        try {
            const response = await fetch('/centrifugo/token/', {credentials: 'same-origin'});
            if (!response.ok) throw new Error('Не удалось получить токен Centrifugo');
            const config = await response.json();
            const centrifuge = new window.Centrifuge(config.url, {token: config.token});
            const subscription = centrifuge.newSubscription('question:' + questionId);

            subscription.on('publication', function (context) {
                const data = context.data || {};
                if (data.type !== 'new_answer') return;
                if (document.getElementById('answer-' + data.answer_id)) return;

                const currentPage = Number(list.dataset.currentPage || '1');
                const targetPage = Number(data.page_number || 1);
                const cards = list.querySelectorAll(':scope > .answer-card');
                const total = Number(data.total_count || 0);
                if (total) {
                    updateCount(total);
                    updatePagination(total);
                }

                // Do not insert answers belonging to another page, or overflow the page.
                if (targetPage !== currentPage || cards.length >= perPage || Number(data.answer_position) > currentPage * perPage) {
                    window.alert('Появился новый ответ на странице ' + targetPage + '. Используйте пагинацию, чтобы перейти к нему.');
                    return;
                }

                const emptyMessage = document.getElementById('no-answers');
                if (emptyMessage) emptyMessage.remove();
                const wrapper = document.createElement('div');
                wrapper.innerHTML = data.html || '';
                const newAnswer = wrapper.firstElementChild;
                if (newAnswer && cards.length < perPage) {
                    if (!isQuestionAuthor) newAnswer.querySelectorAll('[data-correct-answer]').forEach(form => form.remove());
                    list.append(newAnswer);
                } else {
                    window.alert('Появился новый ответ. Используйте пагинацию, чтобы перейти к нему.');
                }
            });
            subscription.subscribe();
            centrifuge.connect();
        } catch (error) {
            console.error('Centrifugo connection error:', error);
        }
    }
    connect();
})();
