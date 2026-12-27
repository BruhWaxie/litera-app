/**
 * Keeps aria-invalid and aria-describedby synchronized with CSS :user-invalid
 * (plus a WeakMap fallback for browsers without :user-invalid).
 */

export function initAccessibleValidation() {
  if (typeof document === "undefined") return () => {};

  const supportsUserInvalid =
    typeof CSS !== "undefined" &&
    typeof CSS.supports === "function" &&
    CSS.supports("selector(:user-invalid)");

  const dirtyState = new WeakMap();
  const flagged = new WeakSet();
  const announced = new WeakSet();

  const announcer = document.createElement("div");
  announcer.setAttribute("aria-live", "polite");
  announcer.classList.add("visually-hidden");
  document.body.append(announcer);

  let announceTimer;
  let announcedField;

  const linkError = (el, shown) => {
    const errorId = el.dataset?.error;
    if (!errorId) return;
    const ids = (el.getAttribute("aria-describedby") || "")
      .split(/\s+/)
      .filter((id) => id && id !== errorId);
    if (shown) ids.push(errorId);
    if (ids.length) el.setAttribute("aria-describedby", ids.join(" "));
    else el.removeAttribute("aria-describedby");
  };

  const announceError = (el) => {
    const errorId = el.dataset?.error;
    const error = errorId ? document.getElementById(errorId) : null;
    if (!error) return;
    const labelText = el.labels?.[0]?.textContent?.trim() || "";
    const message = error.textContent?.trim() || "";
    if (!message) return;
    clearTimeout(announceTimer);
    announcer.textContent = "";
    announcedField = el;
    announceTimer = setTimeout(() => {
      announcer.textContent = labelText ? `${labelText}: ${message}` : message;
    }, 500);
  };

  const isInvalid = (el) => {
    if (supportsUserInvalid) return el.matches(":user-invalid");
    return el.classList.contains("user-invalid-fallback");
  };

  const syncAria = (el, announce = false) => {
    if (!el?.matches?.("input, select, textarea")) return;
    const invalid = isInvalid(el);
    if (invalid) {
      if (announce && !announced.has(el)) {
        announceError(el);
        announced.add(el);
      }
      el.setAttribute("aria-invalid", "true");
      linkError(el, true);
      flagged.add(el);
    } else if (flagged.has(el) || el.getAttribute("aria-invalid") !== "true") {
      el.setAttribute("aria-invalid", "false");
      linkError(el, false);
      flagged.delete(el);
      announced.delete(el);
      if (announcedField === el) {
        clearTimeout(announceTimer);
        announcer.textContent = "";
      }
    }
  };

  const updateFallback = (el) => {
    if (supportsUserInvalid || !el?.checkValidity) return;
    const valid = el.validity.valid;
    el.classList.toggle("user-invalid-fallback", !valid);
    el.classList.toggle("user-valid-fallback", valid);
  };

  document.querySelectorAll("input, select, textarea").forEach((el) => syncAria(el));

  const onBlur = (e) => {
    const el = e.target;
    if (!supportsUserInvalid && el?.checkValidity) {
      const state = dirtyState.get(el) || { interacted: false, blurred: false };
      state.blurred = true;
      dirtyState.set(el, state);
      if (state.interacted) updateFallback(el);
    }
    syncAria(el, true);
  };

  const onInput = (e) => {
    const el = e.target;
    if (!supportsUserInvalid && el?.checkValidity) {
      const state = dirtyState.get(el) || { interacted: false, blurred: false };
      state.interacted = true;
      dirtyState.set(el, state);
      if (state.blurred) updateFallback(el);
    }
    if (el?.hasAttribute?.("aria-invalid")) syncAria(el);
  };

  const onChange = (e) => {
    const el = e.target;
    if (!supportsUserInvalid && el?.checkValidity) {
      dirtyState.set(el, { interacted: true, blurred: true });
      updateFallback(el);
    }
    syncAria(el, true);
  };

  const onInvalid = (e) => {
    const el = e.target;
    if (!supportsUserInvalid && el?.checkValidity) {
      dirtyState.set(el, { interacted: true, blurred: true });
      updateFallback(el);
    }
    announced.add(el);
    syncAria(el);
  };

  document.addEventListener("blur", onBlur, true);
  document.addEventListener("input", onInput);
  document.addEventListener("change", onChange, true);
  document.addEventListener("invalid", onInvalid, true);

  return () => {
    clearTimeout(announceTimer);
    announcer.remove();
    document.removeEventListener("blur", onBlur, true);
    document.removeEventListener("input", onInput);
    document.removeEventListener("change", onChange, true);
    document.removeEventListener("invalid", onInvalid, true);
  };
}
