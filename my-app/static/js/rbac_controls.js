(function () {
  'use strict';

  const state = window.INVISAP_RBAC || {};
  const permissions = state.permissions || {};
  const routes = state.routes || [];
  const compiledRoutes = routes.map(function (route) {
    try {
      return { route: route, pattern: new RegExp(route.pattern) };
    } catch (error) {
      console.error('Política RBAC de ruta inválida:', route.pattern, error);
      return null;
    }
  }).filter(Boolean);
  const actionLabels = {
    crear: 'crear',
    editar: 'modificar',
    eliminar: 'eliminar',
    ver: 'ver'
  };

  function canPerform(modules, action) {
    if (!Array.isArray(modules) || !modules.length || !action) return false;
    return modules.every(function (module) {
      return permissions[module] && permissions[module][action] === true;
    });
  }

  function resolvePolicy(url, method) {
    let path;
    try {
      const parsed = new URL(url || window.location.href, window.location.origin);
      if (parsed.origin !== window.location.origin) return null;
      path = parsed.pathname;
    } catch (error) {
      return null;
    }

    const match = compiledRoutes.find(function (candidate) {
      return Object.prototype.hasOwnProperty.call(
        candidate.route.actions || {}, method
      ) && candidate.pattern.test(path);
    });
    return match ? {
      modules: match.route.modules,
      action: match.route.actions[method]
    } : null;
  }

  function showDeniedMessage(action) {
    const message = 'No tienes permiso para ' + (actionLabels[action] || 'realizar esta acción') + '.';
    if (window.Swal && typeof window.Swal.fire === 'function') {
      window.Swal.fire({ icon: 'warning', title: 'Permiso denegado', text: message });
    } else {
      window.alert(message);
    }
  }

  function disableControl(control, action) {
    if (!control || control.dataset.rbacDenied === 'true') return;

    control.dataset.rbacWasDisabled = String(Boolean(control.disabled));
    control.dataset.rbacHadDisabledClass = String(control.classList.contains('disabled'));
    if ('disabled' in control) {
      control.disabled = true;
    } else {
      control.classList.add('disabled');
      control.setAttribute('aria-disabled', 'true');
      control.setAttribute('tabindex', '-1');
      control.addEventListener('click', function (event) {
        event.preventDefault();
        event.stopImmediatePropagation();
        showDeniedMessage(action);
      }, true);
    }

    control.dataset.rbacDenied = 'true';
    if (!control.title) {
      control.title = 'No tienes permiso para ' + (actionLabels[action] || 'realizar esta acción') + '.';
    }
  }

  function enableControl(control) {
    if (!control || control.dataset.rbacDenied !== 'true') return;
    if ('disabled' in control) {
      control.disabled = control.dataset.rbacWasDisabled === 'true';
    } else if (control.dataset.rbacHadDisabledClass !== 'true') {
      control.classList.remove('disabled');
      control.removeAttribute('aria-disabled');
      control.removeAttribute('tabindex');
    }
    delete control.dataset.rbacDenied;
    delete control.dataset.rbacWasDisabled;
    delete control.dataset.rbacHadDisabledClass;
  }

  function applyPolicy(control, policy) {
    if (!policy) return;
    if (policy.action && canPerform(policy.modules, policy.action)) {
      enableControl(control);
    } else {
      disableControl(control, policy.action);
    }
  }

  function policyForForm(form) {
    const explicitModule = form.dataset.rbacModule;
    const explicitAction = form.dataset.rbacAction;
    if (explicitModule && explicitAction) {
      return { modules: [explicitModule], action: explicitAction };
    }

    const method = (form.method || 'GET').toUpperCase();
    const policy = resolvePolicy(form.action, method);
    if (policy) return policy;
    if (method !== 'GET' && method !== 'HEAD') {
      return {
        modules: [explicitModule || state.module].filter(Boolean),
        action: null
      };
    }
    return null;
  }

  function formSubmitters(form) {
    const submitters = Array.from(
      form.querySelectorAll('button[type="submit"], button:not([type]), input[type="submit"]')
    );
    if (form.id) {
      document.querySelectorAll('[form]').forEach(function (control) {
        if (control.getAttribute('form') === form.id) submitters.push(control);
      });
    }
    return submitters;
  }

  function applyToForm(form) {
    const policy = policyForForm(form);
    if (!policy) return;

    const allowed = Boolean(policy.action) && canPerform(policy.modules, policy.action);
    formSubmitters(form).forEach(function (control) {
      if (allowed) enableControl(control);
      else disableControl(control, policy.action);
    });
    if (!form.dataset.rbacSubmitGuarded) {
      form.addEventListener('submit', function (event) {
        const currentPolicy = policyForForm(form);
        if (currentPolicy && currentPolicy.action
            && canPerform(currentPolicy.modules, currentPolicy.action)) return;
        event.preventDefault();
        showDeniedMessage(currentPolicy && currentPolicy.action);
      });
      form.dataset.rbacSubmitGuarded = 'true';
    }
  }

  function applyExplicitActions() {
    document.querySelectorAll('[data-rbac-action]').forEach(function (control) {
      const module = control.dataset.rbacModule || state.module;
      const action = control.dataset.rbacAction;
      if (!canPerform([module], action)) disableControl(control, action);
      else enableControl(control);
    });

    document.querySelectorAll('.btn-accion-editar').forEach(function (control) {
      const module = control.dataset.rbacModule || state.module;
      if (!canPerform([module], 'editar')) disableControl(control, 'editar');
      else enableControl(control);
    });
    document.querySelectorAll('.btn-accion-eliminar').forEach(function (control) {
      const module = control.dataset.rbacModule || state.module;
      if (!canPerform([module], 'eliminar')) disableControl(control, 'eliminar');
      else enableControl(control);
    });
    document.querySelectorAll('.btn-accion-crear').forEach(function (control) {
      const module = control.dataset.rbacModule || state.module;
      if (!canPerform([module], 'crear')) disableControl(control, 'crear');
      else enableControl(control);
    });
  }

  function applyRouteActions() {
    document.querySelectorAll('a[href]').forEach(function (anchor) {
      applyPolicy(anchor, resolvePolicy(anchor.href, 'GET'));
    });
    document.querySelectorAll('form').forEach(applyToForm);
  }

  function applyModalTriggers() {
    document.querySelectorAll('[data-bs-target]').forEach(function (trigger) {
      if (trigger.dataset.rbacAction) {
        const module = trigger.dataset.rbacModule || state.module;
        if (!canPerform([module], trigger.dataset.rbacAction)) {
          disableControl(trigger, trigger.dataset.rbacAction);
        } else {
          enableControl(trigger);
        }
        return;
      }
      const target = document.querySelector(trigger.getAttribute('data-bs-target'));
      if (!target) return;
      const forms = Array.from(target.querySelectorAll('form'));
      const policies = forms.map(policyForForm).filter(Boolean);
      const denied = policies.find(function (policy) {
        return !policy.action || !canPerform(policy.modules, policy.action);
      });
      if (denied) disableControl(trigger, denied.action);
      else enableControl(trigger);
    });
  }

  function applyRbac() {
    applyExplicitActions();
    applyRouteActions();
    applyModalTriggers();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', applyRbac, { once: true });
  } else {
    applyRbac();
  }

  const observer = new MutationObserver(function () {
    applyRbac();
  });
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['data-rbac-action', 'data-rbac-module'],
    childList: true,
    subtree: true
  });
})();
