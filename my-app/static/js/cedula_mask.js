(function () {
  'use strict';

  const FIELD_SELECTOR = 'input[name]';
  const VALIDATED_PATTERN = '(?:[0-9]{7,8}|[0-9]{1,2}[.][0-9]{3}[.][0-9]{3})';
  const FILTER_PATTERN = '(?:[0-9]{1,8}|[0-9]{1,3}[.][0-9]{3}|[0-9]{1,2}[.][0-9]{3}[.][0-9]{1,3})';

  function isCedulaField(input) {
    return input.name.toLowerCase().indexOf('cedula') !== -1 &&
      input.type !== 'hidden' &&
      input.type !== 'checkbox' &&
      input.type !== 'radio';
  }

  function digitsOnly(value) {
    return String(value || '').replace(/\D/g, '');
  }

  function formatTyping(value) {
    const digits = digitsOnly(value);
    if (digits.length > 8) return digits;
    return digits.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  }

  function formatDisplay(value) {
    const text = String(value == null ? '' : value).trim();
    const digits = digitsOnly(text);
    if ((digits.length === 7 || digits.length === 8) && /^[\d.]+$/.test(text)) {
      return formatTyping(digits);
    }
    return text;
  }

  function normalize(value) {
    return String(value || '').replace(/\./g, '').trim();
  }

  function caretAfterDigits(value, digitsBeforeCaret) {
    if (digitsBeforeCaret <= 0) return 0;
    let found = 0;
    for (let index = 0; index < value.length; index += 1) {
      if (/\d/.test(value[index])) found += 1;
      if (found === digitsBeforeCaret) return index + 1;
    }
    return value.length;
  }

  function bindFormData(form) {
    if (form.dataset.cedulaFormDataBound === 'true') return;
    form.dataset.cedulaFormDataBound = 'true';
    form.addEventListener('formdata', function (event) {
      const inputsByName = new Map();
      form.querySelectorAll('input[data-cedula-mask="true"][name]').forEach(function (input) {
        if (input.disabled) return;
        if (!inputsByName.has(input.name)) inputsByName.set(input.name, []);
        inputsByName.get(input.name).push(input);
      });

      inputsByName.forEach(function (inputs, name) {
        event.formData.delete(name);
        inputs.forEach(function (input) {
          event.formData.append(name, normalize(input.value));
        });
      });
    });
  }

  function initializeField(input) {
    if (!isCedulaField(input) || input.dataset.cedulaMask === 'true') return;
    input.dataset.cedulaMask = 'true';
    input.inputMode = 'numeric';
    input.maxLength = 10;
    if (input.hasAttribute('pattern')) {
      input.setAttribute(
        'pattern',
        input.dataset.cedulaPartial === 'true' ? FILTER_PATTERN : VALIDATED_PATTERN
      );
    }
    if (!input.title) {
      input.title = input.dataset.cedulaPartial === 'true'
        ? 'Filtro de cédula: ingresa hasta 8 dígitos.'
        : 'Cédula de 7 u 8 dígitos; los puntos se agregan automáticamente.';
    }
    input.value = formatTyping(input.value);

    input.addEventListener('input', function () {
      const cursor = input.selectionStart;
      const digitsBeforeCaret = digitsOnly(input.value.slice(0, cursor)).length;
      const formatted = formatTyping(input.value);
      input.value = formatted;
      const nextCaret = caretAfterDigits(formatted, digitsBeforeCaret);
      input.setSelectionRange(nextCaret, nextCaret);
    });

    if (input.form) bindFormData(input.form);
  }

  function scan(root) {
    if (!root || !root.querySelectorAll) return;
    if (root.matches && root.matches(FIELD_SELECTOR)) initializeField(root);
    root.querySelectorAll(FIELD_SELECTOR).forEach(initializeField);
    if (root.tagName === 'FORM') bindFormData(root);
    root.querySelectorAll('form').forEach(bindFormData);
  }

  window.INVISAPCedula = Object.freeze({
    format: formatDisplay,
    normalize: normalize
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      scan(document);
    }, { once: true });
  } else {
    scan(document);
  }

  if (window.MutationObserver && document.documentElement) {
    const observer = new MutationObserver(function (mutations) {
      mutations.forEach(function (mutation) {
        mutation.addedNodes.forEach(function (node) {
          if (node.nodeType === Node.ELEMENT_NODE) scan(node);
        });
      });
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
  }
})();
