(function () {
    function currentLocalDate() {
        const now = new Date();
        const pad = (value) => String(value).padStart(2, '0');
        return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
    }

    function defaultDateInput(input) {
        if (input.closest('[data-invisap-no-auto-date]')) return;

        const autoDate = input.dataset.invisapAutoDate;
        if (autoDate) {
            if (input.value === autoDate) {
                input.value = currentLocalDate();
                input.dataset.invisapAutoDate = input.value;
            } else {
                delete input.dataset.invisapAutoDate;
            }
            return;
        }

        if (input.dataset.invisapManualDate) return;

        const existingValue = input.getAttribute('value');
        if (!input.value && !existingValue) {
            input.value = currentLocalDate();
            input.dataset.invisapAutoDate = input.value;
        }
    }

    function defaultDateInputs(root) {
        const container = root || document;
        container.querySelectorAll('input[type="date"]').forEach(defaultDateInput);
    }

    window.INVISAP_defaultDateInputs = defaultDateInputs;
    defaultDateInputs();

    document.addEventListener('focusin', (event) => {
        if (event.target.matches && event.target.matches('input[type="date"]')) {
            defaultDateInput(event.target);
        }
    });

    ['input', 'change'].forEach((eventName) => {
        document.addEventListener(eventName, (event) => {
            const input = event.target;
            if (input.matches && input.matches('input[type="date"]')) {
                delete input.dataset.invisapAutoDate;
                input.dataset.invisapManualDate = 'true';
            }
        });
    });

    document.addEventListener('show.bs.modal', (event) => {
        defaultDateInputs(event.target);
    });

    document.addEventListener('submit', (event) => {
        defaultDateInputs(event.target);
    }, true);

    document.addEventListener('reset', (event) => {
        const form = event.target;
        form.querySelectorAll('input[type="date"]').forEach((input) => {
            delete input.dataset.invisapAutoDate;
            delete input.dataset.invisapManualDate;
        });
        window.setTimeout(() => defaultDateInputs(form), 0);
    });

    document.addEventListener('visibilitychange', () => {
        if (!document.hidden) defaultDateInputs();
    });

    function scheduleMidnightRefresh() {
        const now = new Date();
        const midnight = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
        window.setTimeout(() => {
            defaultDateInputs();
            scheduleMidnightRefresh();
        }, midnight.getTime() - now.getTime());
    }

    scheduleMidnightRefresh();
})();
