/** View navigation only: never resets model state or reconstructs any pane. */
export function bindWorkbenchPanes() {
  const id = name => document.getElementById(name);
  const workspace = id('workbench'), divider = id('workbench-divider');
  const controls = id('workbench-controls'), plots = id('workbench-plots');
  const tabs = document.querySelector('.workbench-tabs');
  const mobile = id('workbench-mobile'), mobileActions = id('mobile-plot-actions');
  const actions = id('plot-action-bar');
  const topbar = document.querySelector('.topbar');
  const plotHeader = plots.querySelector('.plot-pane-header');
  const wide = matchMedia('(min-width: 1101px)');
  const tabsButtons = [...tabs.querySelectorAll('[data-workbench-view]')];
  let desiredWidth = null, drag = null;
  const bounds = () => [320, Math.min(720, workspace.clientWidth - 560)];
  function updateDivider() {
    if (!wide.matches) return;
    const [min, max] = bounds();
    if (desiredWidth !== null) {
      workspace.style.setProperty('--controls-width', Math.min(max, Math.max(min, desiredWidth)) + 'px');
    }
    const current = Math.round(controls.getBoundingClientRect().width);
    for (const [key, value] of Object.entries({min, max, now: current})) {
      divider.setAttribute('aria-value' + key, String(value));
    }
  }
  function syncLayout() {
    const host = wide.matches ? plotHeader : mobileActions;
    if (actions.parentElement !== host) {
      const active = actions.contains(document.activeElement) ? document.activeElement : null;
      host.prepend(actions);
      active?.focus({preventScroll:true});
    }
    workspace.dataset.layout = wide.matches ? 'panes' : 'tabs';
    workspace.style.setProperty('--workbench-top', topbar.getBoundingClientRect().height + 'px');
    workspace.style.setProperty('--workbench-tabs-height', mobile.getBoundingClientRect().height + 'px');
    if (!wide.matches) {
      // Keep focused legacy controls visible when the viewport crosses the breakpoint.
      const pane = document.activeElement?.closest('[id^="workbench-"]:is(.controls-panel,.main-panel,.fit-rail)');
      if (pane) selectView(pane.id.slice('workbench-'.length), false);
    }
    updateDivider();
  }
  function selectView(name, scroll = true) {
    workspace.dataset.view = name;
    for (const button of tabsButtons) button.setAttribute('aria-pressed', String(button.dataset.workbenchView === name));
    if (scroll && !wide.matches) {
      const offset = mobile.getBoundingClientRect().height;
      window.scrollTo({top: workspace.getBoundingClientRect().top + scrollY - offset});
    }
  }
  for (const button of tabsButtons) button.addEventListener('click', () => selectView(button.dataset.workbenchView));
  for (const button of plotHeader.querySelectorAll('[data-jump-to]')) {
    button.addEventListener('click', () => {
      const heading = id(button.dataset.jumpTo);
      if (!heading.getClientRects().length) return;
      const gap = plotHeader.getBoundingClientRect().height + 10;
      if (wide.matches) {
        plots.scrollTop += heading.getBoundingClientRect().top - plots.getBoundingClientRect().top - gap;
      } else {
        window.scrollTo({top: heading.getBoundingClientRect().top + scrollY - mobile.getBoundingClientRect().height - gap});
      }
    });
  }
  divider.addEventListener('pointerdown', event => {
    if (event.button !== 0 || !wide.matches) return;
    drag = {id: event.pointerId, x: event.clientX, width: controls.getBoundingClientRect().width};
    divider.setPointerCapture(event.pointerId);
    divider.dataset.dragging = '';
    event.preventDefault();
  });
  divider.addEventListener('pointermove', event => {
    if (event.pointerId !== drag?.id || !wide.matches) return;
    desiredWidth = drag.width + event.clientX - drag.x;
    updateDivider();
  });
  function endDrag(event) {
    if (event.pointerId !== drag?.id) return;
    drag = null;
    delete divider.dataset.dragging;
  }
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) divider.addEventListener(event, endDrag);
  divider.addEventListener('keydown', event => {
    const [min, max] = bounds();
    const current = controls.getBoundingClientRect().width, step = event.shiftKey ? 48 : 16;
    const widths = {ArrowLeft: current - step, ArrowRight: current + step, Home: min, End: max};
    if (!Object.hasOwn(widths, event.key)) return;
    event.preventDefault();
    desiredWidth = widths[event.key];
    updateDivider();
  });
  divider.addEventListener('dblclick', () => {
    desiredWidth = null;
    workspace.style.removeProperty('--controls-width');
    updateDivider();
  });
  const observer = new ResizeObserver(syncLayout);
  observer.observe(topbar);
  observer.observe(mobile);
  observer.observe(workspace);
  wide.addEventListener('change', syncLayout);
  syncLayout();
}
