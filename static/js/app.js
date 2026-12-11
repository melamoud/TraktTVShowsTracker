/* Client helpers for CSRF-aware fetch and catalog actions. */

function csrfToken() {
  const el = document.querySelector('meta[name="csrf-token"]');
  return el ? el.getAttribute('content') : '';
}

function userFacingError(message, fallback) {
  /** Keep alerts short; never surface SQL / stack traces in the browser. */
  const fb = fallback || 'Something went wrong. Please try again.';
  const msg = message == null ? '' : String(message).trim();
  if (!msg) return fb;
  if (
    msg.length > 180
    || /sqlalchemy|IntegrityError|OperationalError|Traceback|SQL:|UNIQUE constraint/i.test(msg)
  ) {
    return fb;
  }
  return msg;
}

async function apiPost(url, body) {
  body = body || {};
  const resp = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': csrfToken(),
      'X-Requested-With': 'XMLHttpRequest',
    },
    body: JSON.stringify(body),
  });
  const data = await resp.json().catch(function () { return {}; });
  if (!resp.ok || data.success === false) {
    throw new Error(userFacingError(data.message, 'Request failed'));
  }
  return data;
}

async function apiGet(url) {
  const resp = await fetch(url, {
    method: 'GET',
    headers: {
      'X-Requested-With': 'XMLHttpRequest',
      'Accept': 'application/json',
    },
  });
  const data = await resp.json().catch(function () { return {}; });
  if (!resp.ok || data.success === false) {
    throw new Error(userFacingError(data.message, 'Request failed'));
  }
  return data;
}

let pageReloadPending = false;
let pageLoadingKeyHandler = null;

const SCROLL_KEEP_KEY = 'tvtracker-keep-scroll';

function rememberScroll(anchor) {
  /** Remember where the user was so the next load of this page does not jump to the top. */
  let anchorId = '';
  let anchorTop = 0;
  const card = anchor && anchor.closest ? anchor.closest('[id^="alert-"]') : null;
  if (card) {
    anchorId = card.id;
    anchorTop = card.getBoundingClientRect().top;
  }
  try {
    sessionStorage.setItem(SCROLL_KEEP_KEY, JSON.stringify({
      path: location.pathname,
      y: window.scrollY || document.documentElement.scrollTop || 0,
      anchorId: anchorId,
      anchorTop: anchorTop,
    }));
  } catch (err) {}
}

function restoreRememberedScroll() {
  let saved = null;
  try {
    saved = JSON.parse(sessionStorage.getItem(SCROLL_KEEP_KEY) || 'null');
  } catch (err) {
    saved = null;
  }
  try { sessionStorage.removeItem(SCROLL_KEEP_KEY); } catch (err) {}
  if (!saved || saved.path !== location.pathname) return;
  const y = Number(saved.y) || 0;
  const anchorTop = Number(saved.anchorTop) || 0;
  function apply() {
    const card = saved.anchorId ? document.getElementById(saved.anchorId) : null;
    if (card) {
      const delta = card.getBoundingClientRect().top - anchorTop;
      if (Math.abs(delta) > 1) window.scrollBy(0, delta);
      return;
    }
    if (y > 0) window.scrollTo(0, y);
  }
  apply();
  window.addEventListener('load', apply);
  window.addEventListener('pageshow', apply);
  requestAnimationFrame(apply);
  setTimeout(apply, 50);
  setTimeout(apply, 300);
}

function requestReload() {
  /** Mark a reload as pending so loading feedback is not cleared before the page unloads. */
  pageReloadPending = true;
  rememberScroll(document.activeElement);
  location.reload();
}

document.addEventListener('submit', function (ev) {
  const form = ev.target;
  if (!form || String(form.method || '').toLowerCase() !== 'post') return;
  rememberScroll(form);
}, true);

restoreRememberedScroll();

function showPageLoading(message) {
  const overlay = document.getElementById('page-loading');
  const msg = document.getElementById('page-loading-message');
  if (msg) msg.textContent = message || 'Loading…';
  if (overlay) overlay.hidden = false;
  document.body.classList.add('page-loading-active');
  if (!pageLoadingKeyHandler) {
    pageLoadingKeyHandler = function (ev) {
      if (ev.key === 'Escape') dismissPageLoading();
    };
    document.addEventListener('keydown', pageLoadingKeyHandler);
  }
}

function hidePageLoading() {
  const overlay = document.getElementById('page-loading');
  if (overlay) overlay.hidden = true;
  document.body.classList.remove('page-loading-active');
  if (pageLoadingKeyHandler) {
    document.removeEventListener('keydown', pageLoadingKeyHandler);
    pageLoadingKeyHandler = null;
  }
}

function dismissPageLoading() {
  /** User bail-out when the overlay is stuck; does not cancel an in-flight fetch. */
  pageReloadPending = false;
  hidePageLoading();
  document.querySelectorAll('button[disabled], select[disabled]').forEach(function (el) {
    // Re-enable controls that the action handlers disabled under the overlay.
    if (el.closest('#page-loading')) return;
    el.disabled = false;
  });
}

document.addEventListener('click', function (ev) {
  const dismissBtn = ev.target.closest('#page-loading-dismiss');
  if (!dismissBtn) return;
  ev.preventDefault();
  ev.stopPropagation();
  dismissPageLoading();
});

function splitPipeList(raw) {
  if (!raw) return [];
  return String(raw).split('|').map(function (s) { return s.trim(); }).filter(Boolean);
}

function namesMatch(a, b) {
  function norm(s) {
    return String(s || '')
      .toLowerCase()
      .replace(/\+/g, ' plus ')
      .replace(/[^a-z0-9]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }
  const x = norm(a);
  const y = norm(b);
  if (!x || !y) return false;
  return x === y || x.indexOf(y) !== -1 || y.indexOf(x) !== -1;
}

function normalizeServiceName(name) {
  return String(name || '')
    .toLowerCase()
    .replace(/\+/g, ' plus ')
    .replace(/[^a-z0-9]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function foundOnLinkMaps() {
  const el = document.getElementById('found-on-link-maps');
  if (!el) return { base_urls: {}, search_templates: {} };
  try {
    const data = JSON.parse(el.textContent || '{}');
    return {
      base_urls: data.base_urls || {},
      search_templates: data.search_templates || {},
    };
  } catch (err) {
    return { base_urls: {}, search_templates: {} };
  }
}

function applySearchTemplate(tmpl, titleText, quotedText) {
  const template = String(tmpl || '').trim();
  const text = String(titleText || '').trim();
  if (!template || !text) return null;
  const encPct = encodeURIComponent(text);
  const encPlus = encodeURIComponent(text).replace(/%20/g, '+');
  const quoted = String(quotedText || '').trim() || text;
  const encQuoted = encodeURIComponent(quoted).replace(/%20/g, '+');
  const out = template
    .replace(/<title>/g, encPct)
    .replace(/\{title\}/g, encPct)
    .replace(/\{qt\}/g, encQuoted)
    .replace(/\{q\}/g, encPlus);
  if (out === template) return null;
  return out;
}

function foundOnOpenUrl(serviceLabel, title, year) {
  /** Mirror services.found_on_links.found_on_open_url for dialog Search links. */
  const label = String(serviceLabel || '').trim();
  if (!label) return null;
  const key = normalizeServiceName(label);
  if (key === 'cable dvr' || key === 'other' || key === 'cable' || key === 'dvr') {
    return null;
  }

  const bits = [];
  const t = String(title || '').trim();
  if (t) {
    bits.push(t);
    if (year) bits.push(String(year));
  }
  const titleText = bits.join(' ');
  const cleanTitle = t.replace(/"/g, '');
  const quotedText = cleanTitle ? ('"' + cleanTitle + '"' + (year ? ' ' + String(year) : '')) : '';
  const maps = foundOnLinkMaps();
  const tmpl = maps.search_templates[key];
  if (tmpl && titleText) {
    const filled = applySearchTemplate(tmpl, titleText, quotedText);
    if (filled) return filled;
  }

  const base = maps.base_urls[key] || '';
  if (base && titleText) {
    let host = '';
    try {
      host = new URL(base).hostname || '';
    } catch (err) {
      host = '';
    }
    if (host) {
      return 'https://www.google.com/search?q=' + encodeURIComponent('site:' + host + ' ' + titleText);
    }
  }
  if (base) return base;
  if (titleText) {
    return 'https://www.google.com/search?q=' + encodeURIComponent(label + ' ' + titleText);
  }
  return null;
}

function renderListsOptions(optionsEl, lists, defaults) {
  optionsEl.innerHTML = '';
  if (!lists.length) {
    optionsEl.innerHTML = '<p class="muted">No lists available.</p>';
    return;
  }
  const defaultSet = {};
  (defaults || []).forEach(function (id) {
    defaultSet[String(id)] = true;
  });
  lists.forEach(function (lst) {
    const label = document.createElement('label');
    if (lst.kind === 'watchlist') {
      label.classList.add('provider-listed');
    }
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.name = 'list_membership';
    input.value = lst.id;
    input.checked = !!lst.selected;
    const name = document.createElement('span');
    name.className = 'found-on-name';
    name.textContent = lst.name || lst.id;
    label.appendChild(input);
    label.appendChild(name);
    if (defaultSet[String(lst.id)]) {
      const mark = document.createElement('span');
      mark.className = 'muted list-default-mark';
      mark.textContent = 'default';
      label.appendChild(mark);
    }
    optionsEl.appendChild(label);
  });
}

function openListsDialog(opts) {
  opts = opts || {};
  const mode = opts.mode || 'membership';
  const mediaType = opts.mediaType;
  const traktId = opts.traktId;
  const title = opts.title || '';
  const presetLists = opts.lists || null;

  const modal = document.getElementById('lists-modal');
  const headingEl = document.getElementById('lists-heading');
  const titleEl = document.getElementById('lists-title');
  const statusEl = document.getElementById('lists-status');
  const hintEl = document.getElementById('lists-hint');
  const options = document.getElementById('lists-options');
  const loadingEl = document.getElementById('lists-loading');
  const errorEl = document.getElementById('lists-error');
  const saveBtn = document.getElementById('lists-save');
  const cancelBtn = document.getElementById('lists-cancel');
  const applyDefaultsBtn = document.getElementById('lists-apply-defaults');
  const removeAllBtn = document.getElementById('lists-remove-all');

  if (!modal || !options || !saveBtn || !cancelBtn) {
    return Promise.resolve(null);
  }
  if (mode === 'membership' && (!mediaType || traktId === null || traktId === '')) {
    return Promise.resolve(null);
  }

  if (headingEl) {
    headingEl.textContent = mode === 'filter' ? 'Filter by lists' : 'Set lists';
  }
  if (statusEl) {
    statusEl.textContent = '';
    statusEl.hidden = mode === 'filter';
  }
  if (hintEl) {
    hintEl.textContent = mode === 'filter'
      ? 'Choose which lists to show on this page. Same lists as Preferences (Show in menu).'
      : 'Toggle lists and Save to set membership for this title.';
  }
  if (titleEl) {
    titleEl.textContent = mode === 'filter'
      ? (opts.subtitle || '')
      : (title ? ('Title: ' + title) : '');
  }
  options.innerHTML = '';
  if (errorEl) {
    errorEl.hidden = true;
    errorEl.textContent = '';
  }
  if (loadingEl) loadingEl.hidden = mode !== 'membership';
  saveBtn.disabled = mode === 'membership';
  if (applyDefaultsBtn) {
    applyDefaultsBtn.hidden = mode !== 'membership';
    applyDefaultsBtn.disabled = true;
  }
  if (removeAllBtn) {
    removeAllBtn.hidden = mode !== 'membership';
    removeAllBtn.disabled = true;
  }
  modal.hidden = false;
  document.body.classList.add('modal-open');

  return new Promise(function (resolve) {
    let settled = false;
    let defaultIds = [];

    function cleanup(result) {
      if (settled) return;
      settled = true;
      modal.hidden = true;
      document.body.classList.remove('modal-open');
      saveBtn.removeEventListener('click', onSave);
      cancelBtn.removeEventListener('click', onCancel);
      if (applyDefaultsBtn) applyDefaultsBtn.removeEventListener('click', onApplyDefaults);
      if (removeAllBtn) removeAllBtn.removeEventListener('click', onRemoveAll);
      modal.removeEventListener('click', onBackdrop);
      document.removeEventListener('keydown', onKey);
      resolve(result);
    }

    function onSave(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      const checked = options.querySelectorAll('input[name="list_membership"]:checked');
      const selected = [];
      checked.forEach(function (el) {
        if (el.value) selected.push(el.value);
      });
      cleanup(selected);
    }

    function onCancel(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      cleanup(null);
    }

    function onApplyDefaults(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      options.querySelectorAll('input[name="list_membership"]').forEach(function (el) {
        if (defaultIds.indexOf(el.value) !== -1) {
          el.checked = true;
        }
      });
    }

    function onRemoveAll(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      if (!window.confirm('Remove this title from all lists shown here?')) return;
      cleanup([]);
    }

    function onBackdrop(ev) {
      if (ev.target === modal) cleanup(null);
    }

    function onKey(ev) {
      if (ev.key === 'Escape') cleanup(null);
    }

    saveBtn.addEventListener('click', onSave);
    cancelBtn.addEventListener('click', onCancel);
    if (applyDefaultsBtn) applyDefaultsBtn.addEventListener('click', onApplyDefaults);
    if (removeAllBtn) removeAllBtn.addEventListener('click', onRemoveAll);
    modal.addEventListener('click', onBackdrop);
    document.addEventListener('keydown', onKey);

    if (mode === 'filter') {
      if (loadingEl) loadingEl.hidden = true;
      renderListsOptions(options, presetLists || []);
      saveBtn.disabled = false;
      return;
    }

    apiGet('/api/lists/membership/' + mediaType + '/' + traktId)
      .then(function (data) {
        if (settled) return;
        if (loadingEl) loadingEl.hidden = true;
        defaultIds = (data.defaults || []).map(String);
        const lists = data.lists || [];
        renderListsOptions(options, lists, defaultIds);
        const onNames = lists.filter(function (lst) { return lst.on_list; })
          .map(function (lst) { return lst.name || lst.id; });
        if (statusEl) {
          statusEl.hidden = false;
          statusEl.textContent = onNames.length
            ? ('Currently on: ' + onNames.join(', '))
            : 'Not on any list yet';
        }
        if (hintEl) {
          hintEl.textContent = onNames.length
            ? 'Toggle lists and Save to update membership. Use Remove from all lists to clear everything.'
            : 'Not on any list — check lists or Apply my defaults, then Save.';
        }
        if (applyDefaultsBtn) applyDefaultsBtn.disabled = false;
        if (removeAllBtn) removeAllBtn.disabled = !onNames.length;
        saveBtn.disabled = false;
      })
      .catch(function (err) {
        if (settled) return;
        if (loadingEl) loadingEl.hidden = true;
        if (errorEl) {
          errorEl.hidden = false;
          errorEl.textContent = err.message || String(err);
        }
        saveBtn.disabled = true;
        if (applyDefaultsBtn) applyDefaultsBtn.disabled = true;
        if (removeAllBtn) removeAllBtn.disabled = true;
      });
  });
}

function openFoundOnDialog(opts) {
  opts = opts || {};
  const title = opts.title || '';
  const year = opts.year || null;
  const providers = opts.providers || [];
  const selected = opts.selected || [];

  const modal = document.getElementById('found-on-modal');
  const other = document.getElementById('found-on-other');
  const titleEl = document.getElementById('found-on-title');
  const saveBtn = document.getElementById('found-on-save');
  const cancelBtn = document.getElementById('found-on-cancel');

  if (!modal || !saveBtn || !cancelBtn) {
    const fallback = window.prompt('Found on which service? (comma-separated)', selected.join(', ') || 'Netflix');
    if (!fallback) return Promise.resolve(null);
    return Promise.resolve(
      fallback.split(',').map(function (s) { return s.trim(); }).filter(Boolean)
    );
  }

  if (titleEl) {
    titleEl.textContent = title ? ('Title: ' + title) : '';
  }
  if (other) {
    other.value = '';
  }

  const rows = modal.querySelectorAll('#found-on-options .found-on-option[data-service-name]');
  rows.forEach(function (row) {
    const name = row.getAttribute('data-service-name') || '';
    const input = row.querySelector('input[type="checkbox"]');
    const listed = row.querySelector('.found-on-listed');
    const searchLink = row.querySelector('.found-on-search');
    const isListed = providers.some(function (p) { return namesMatch(p, name); });
    const isSelected = selected.some(function (s) { return namesMatch(s, name); });
    row.classList.toggle('provider-listed', isListed);
    if (listed) {
      listed.hidden = !isListed;
    }
    if (input) {
      input.checked = isSelected;
    }
    if (searchLink) {
      const href = foundOnOpenUrl(name, title, year);
      if (href) {
        searchLink.href = href;
        searchLink.hidden = false;
      } else {
        searchLink.removeAttribute('href');
        searchLink.hidden = true;
      }
    }
  });

  modal.hidden = false;
  document.body.classList.add('modal-open');

  return new Promise(function (resolve) {
    function cleanup(result) {
      modal.hidden = true;
      document.body.classList.remove('modal-open');
      saveBtn.removeEventListener('click', onSave);
      cancelBtn.removeEventListener('click', onCancel);
      modal.removeEventListener('click', onBackdrop);
      document.removeEventListener('keydown', onKey);
      resolve(result);
    }

    function onSave(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      const checked = modal.querySelectorAll('input[name="found_on_service"]:checked');
      const labelsOut = [];
      checked.forEach(function (el) {
        if (el.value) labelsOut.push(el.value);
      });
      const typed = other ? String(other.value || '').trim() : '';
      if (typed) labelsOut.push(typed);
      cleanup(labelsOut);
    }

    function onCancel(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      cleanup(null);
    }

    function onBackdrop(ev) {
      if (ev.target === modal) cleanup(null);
    }

    function onKey(ev) {
      if (ev.key === 'Escape') cleanup(null);
    }

    saveBtn.addEventListener('click', onSave);
    cancelBtn.addEventListener('click', onCancel);
    modal.addEventListener('click', onBackdrop);
    document.addEventListener('keydown', onKey);
  });
}

function openReviewDialog(opts) {
  opts = opts || {};
  const mode = opts.mode || 'review'; // 'review' | 'episode'
  const title = opts.title || '';
  const mediaType = opts.mediaType || (mode === 'episode' ? 'episode' : null);
  const traktId = opts.traktId || null;
  const alreadyWatched = !!opts.watched;
  const modal = document.getElementById('review-modal');
  const headingEl = document.getElementById('review-heading');
  const titleEl = document.getElementById('review-title');
  const hintEl = document.getElementById('review-hint');
  const loadingEl = document.getElementById('review-loading');
  const ratingWrap = document.getElementById('review-rating-wrap');
  const ratingEl = document.getElementById('review-rating');
  const textEl = document.getElementById('review-text');
  const spoilerEl = document.getElementById('review-spoiler');
  const watchWrap = document.getElementById('review-watch-wrap');
  const watchBtn = document.getElementById('review-watch-btn');
  const watchHint = document.getElementById('review-watch-hint');
  const errorEl = document.getElementById('review-error');
  const saveBtn = document.getElementById('review-save');
  const cancelBtn = document.getElementById('review-cancel');

  if (!modal || !textEl || !saveBtn || !cancelBtn) {
    const fallback = window.prompt('Write a Trakt review (at least 5 words):', '');
    if (!fallback) return Promise.resolve(null);
    return Promise.resolve({
      comment: fallback.trim(),
      spoiler: false,
      rating: null,
      ratingAction: null,
      commentId: null,
      markWatched: false,
    });
  }

  const isEpisode = mode === 'episode';
  let initialRating = null;
  let initialComment = '';
  let initialSpoiler = false;
  let commentId = null;

  if (headingEl) {
    headingEl.textContent = isEpisode ? 'Rate / Review episode' : 'Write a review';
  }
  if (hintEl) {
    hintEl.textContent = isEpisode
      ? 'Loaded from Trakt when available. Change rating, review, and/or mark watched — then Save once.'
      : 'Loads your existing Trakt comment when available. Use at least 5 words.';
  }
  if (titleEl) {
    titleEl.textContent = title ? ('About: ' + title) : '';
  }
  if (ratingWrap) ratingWrap.hidden = !isEpisode;
  if (watchWrap) watchWrap.hidden = !isEpisode;
  if (ratingEl) {
    // Hide Clear until we know there is an existing rating.
    const clearOpt = ratingEl.querySelector('option[value="clear"]');
    if (clearOpt) clearOpt.hidden = true;
    ratingEl.value = '';
  }
  textEl.value = '';
  if (spoilerEl) spoilerEl.checked = false;
  if (errorEl) {
    errorEl.hidden = true;
    errorEl.textContent = '';
  }
  if (loadingEl) loadingEl.hidden = true;
  saveBtn.disabled = false;

  let markWatched = false;
  function syncWatchBtn() {
    if (!watchBtn) return;
    if (alreadyWatched) {
      markWatched = false;
      watchBtn.disabled = true;
      watchBtn.setAttribute('aria-pressed', 'false');
      watchBtn.classList.remove('btn-primary');
      watchBtn.textContent = 'Already watched';
      if (watchHint) watchHint.textContent = 'This episode is already in your Trakt history.';
      return;
    }
    watchBtn.disabled = false;
    watchBtn.setAttribute('aria-pressed', markWatched ? 'true' : 'false');
    watchBtn.classList.toggle('btn-primary', markWatched);
    watchBtn.textContent = markWatched ? 'Will mark watched' : 'Mark watched';
    if (watchHint) {
      watchHint.textContent = markWatched
        ? 'Save will also add this episode to watch history.'
        : 'Optional — include a watch mark when you save.';
    }
  }
  syncWatchBtn();

  if (saveBtn) {
    saveBtn.textContent = isEpisode ? 'Save to Trakt' : 'Post to Trakt';
  }

  function applyFeedback(data) {
    data = data || {};
    initialRating = data.rating != null ? Number(data.rating) : null;
    initialComment = String(data.comment || '');
    initialSpoiler = !!data.spoiler;
    commentId = data.comment_id || null;
    if (ratingEl && isEpisode) {
      const clearOpt = ratingEl.querySelector('option[value="clear"]');
      if (clearOpt) clearOpt.hidden = !initialRating;
      ratingEl.value = initialRating ? String(initialRating) : '';
    }
    textEl.value = initialComment;
    if (spoilerEl) spoilerEl.checked = initialSpoiler;
  }

  modal.hidden = false;
  document.body.classList.add('modal-open');

  const loadPromise = (mediaType && traktId)
    ? (async function () {
      if (loadingEl) loadingEl.hidden = false;
      saveBtn.disabled = true;
      try {
        const data = await apiGet('/api/feedback/' + mediaType + '/' + traktId);
        applyFeedback(data);
      } catch (err) {
        if (errorEl) {
          errorEl.textContent = err.message || 'Could not load existing Trakt data.';
          errorEl.hidden = false;
        }
      } finally {
        if (loadingEl) loadingEl.hidden = true;
        saveBtn.disabled = false;
        if (isEpisode && ratingEl) ratingEl.focus();
        else textEl.focus();
      }
    })()
    : Promise.resolve().then(function () {
      if (isEpisode && ratingEl) ratingEl.focus();
      else textEl.focus();
    });

  return new Promise(function (resolve) {
    function cleanup(result) {
      modal.hidden = true;
      document.body.classList.remove('modal-open');
      saveBtn.removeEventListener('click', onSave);
      cancelBtn.removeEventListener('click', onCancel);
      if (watchBtn) watchBtn.removeEventListener('click', onWatchToggle);
      modal.removeEventListener('click', onBackdrop);
      document.removeEventListener('keydown', onKey);
      resolve(result);
    }

    function showError(msg) {
      if (!errorEl) {
        alert(msg);
        return;
      }
      errorEl.textContent = msg;
      errorEl.hidden = false;
    }

    function onWatchToggle(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      if (alreadyWatched) return;
      markWatched = !markWatched;
      syncWatchBtn();
    }

    function onSave(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      const comment = String(textEl.value || '').trim();
      const words = comment.split(/\s+/).filter(Boolean);
      const ratingRaw = ratingEl ? String(ratingEl.value || '') : '';
      let rating = null;
      let ratingAction = null; // 'set' | 'clear' | null
      if (isEpisode) {
        if (ratingRaw === 'clear') {
          if (initialRating) ratingAction = 'clear';
        } else if (ratingRaw) {
          rating = Number(ratingRaw);
          if (rating !== initialRating) ratingAction = 'set';
        }
      }

      const spoilerOn = !!(spoilerEl && spoilerEl.checked);
      const commentChanged = comment !== initialComment || spoilerOn !== initialSpoiler;
      const shouldWriteComment = !!comment && (commentChanged || (!commentId && comment));

      if (comment && words.length < 5) {
        showError(isEpisode
          ? 'Reviews need at least 5 words (or clear the text).'
          : 'Trakt needs at least 5 words.');
        return;
      }

      if (isEpisode) {
        if (!ratingAction && !shouldWriteComment && !markWatched) {
          showError('Change the rating, edit the review, or mark watched.');
          return;
        }
      } else if (!shouldWriteComment) {
        showError('Trakt needs at least 5 words.');
        return;
      }

      cleanup({
        comment: shouldWriteComment ? comment : null,
        spoiler: spoilerOn,
        commentId: commentId,
        rating: rating,
        ratingAction: ratingAction,
        markWatched: isEpisode && markWatched && !alreadyWatched,
      });
    }

    function onCancel(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      cleanup(null);
    }

    function onBackdrop(ev) {
      if (ev.target === modal) cleanup(null);
    }

    function onKey(ev) {
      if (ev.key === 'Escape') cleanup(null);
    }

    saveBtn.addEventListener('click', onSave);
    cancelBtn.addEventListener('click', onCancel);
    if (watchBtn) watchBtn.addEventListener('click', onWatchToggle);
    modal.addEventListener('click', onBackdrop);
    document.addEventListener('keydown', onKey);

    // Keep handlers active while feedback loads; user can cancel anytime.
    loadPromise.catch(function () { /* errors surfaced in dialog */ });
  });
}

function rowContext(btn) {
  const row = btn.closest('[data-trakt-id]');
  const yearRaw = btn.getAttribute('data-year') || (row && row.getAttribute('data-year')) || '';
  const yearNum = parseInt(yearRaw, 10);
  return {
    mediaType: btn.getAttribute('data-media-type') || (row && row.getAttribute('data-media-type')),
    traktId: btn.getAttribute('data-trakt-id') || (row && row.getAttribute('data-trakt-id')),
    title: btn.getAttribute('data-title') || (row && row.getAttribute('data-title')) || '',
    year: Number.isFinite(yearNum) ? yearNum : null,
    providers: splitPipeList(btn.getAttribute('data-providers')),
    foundOn: splitPipeList(btn.getAttribute('data-found-on')),
  };
}

let progressDrawerTraktId = null;
let progressDrawerDirty = false;
let progressDrawerKeyHandler = null;

function isProgressDrawerOpen() {
  const drawer = document.getElementById('progress-drawer');
  return !!(drawer && !drawer.hidden);
}

function closeProgressDrawer() {
  const drawer = document.getElementById('progress-drawer');
  if (!drawer) return;
  drawer.hidden = true;
  document.body.classList.remove('modal-open');
  if (progressDrawerKeyHandler) {
    document.removeEventListener('keydown', progressDrawerKeyHandler);
    progressDrawerKeyHandler = null;
  }
  const dirty = progressDrawerDirty;
  progressDrawerDirty = false;
  progressDrawerTraktId = null;
  if (dirty) {
    requestReload();
  }
}

function setProgressDrawerError(message) {
  const errorEl = document.getElementById('progress-drawer-error');
  const textEl = document.getElementById('progress-drawer-error-text');
  if (!errorEl) return;
  if (textEl) textEl.textContent = message || '';
  else errorEl.textContent = message || '';
  errorEl.hidden = !message;
}

async function refreshProgressDrawer() {
  const body = document.getElementById('progress-drawer-body');
  const loadingEl = document.getElementById('progress-drawer-loading');
  if (!body || !progressDrawerTraktId) return;
  if (loadingEl) loadingEl.hidden = false;
  setProgressDrawerError('');
  try {
    const resp = await fetch(
      '/shows/' + progressDrawerTraktId + '/progress?partial=1',
      {
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'Accept': 'text/html',
        },
      }
    );
    const html = await resp.text();
    if (!resp.ok) {
      const stripped = html.replace(/<[^>]+>/g, '').trim();
      if (resp.status === 429) {
        throw new Error(
          stripped || 'Trakt is rate-limiting right now. Wait a few seconds and retry.'
        );
      }
      throw new Error(stripped || 'Failed to load progress');
    }
    body.innerHTML = html;
  } catch (err) {
    setProgressDrawerError(err.message || String(err));
  } finally {
    if (loadingEl) loadingEl.hidden = true;
  }
}

async function openProgressDrawer(opts) {
  opts = opts || {};
  const traktId = opts.traktId;
  const title = opts.title || '';
  const drawer = document.getElementById('progress-drawer');
  const titleEl = document.getElementById('progress-drawer-title');
  const body = document.getElementById('progress-drawer-body');
  const closeBtn = document.getElementById('progress-drawer-close');
  const retryBtn = document.getElementById('progress-drawer-retry');
  if (!drawer || !body || !traktId) return;

  progressDrawerTraktId = String(traktId);
  progressDrawerDirty = false;
  if (titleEl) titleEl.textContent = title || ('Show ' + traktId);
  body.innerHTML = '';
  setProgressDrawerError('');
  drawer.hidden = false;
  document.body.classList.add('modal-open');

  function onKey(ev) {
    if (ev.key === 'Escape') closeProgressDrawer();
  }
  progressDrawerKeyHandler = onKey;
  document.addEventListener('keydown', onKey);

  if (closeBtn && !closeBtn._progressBound) {
    closeBtn.addEventListener('click', function (ev) {
      ev.preventDefault();
      closeProgressDrawer();
    });
    closeBtn._progressBound = true;
  }
  if (retryBtn && !retryBtn._progressBound) {
    retryBtn.addEventListener('click', function (ev) {
      ev.preventDefault();
      refreshProgressDrawer();
    });
    retryBtn._progressBound = true;
  }
  if (!drawer._progressBound) {
    drawer.addEventListener('click', function (ev) {
      if (ev.target === drawer) closeProgressDrawer();
    });
    drawer._progressBound = true;
  }

  await refreshProgressDrawer();
}

async function afterProgressMutation() {
  if (isProgressDrawerOpen() && progressDrawerTraktId) {
    progressDrawerDirty = true;
    await refreshProgressDrawer();
    return;
  }
  requestReload();
}

document.addEventListener('change', async function (ev) {
  const el = ev.target.closest('select.rate-select');
  if (!el) return;
  const mediaType = el.getAttribute('data-media-type');
  const traktId = el.getAttribute('data-trakt-id');
  if (!mediaType || !traktId) return;
  const value = el.value;
  if (value === '') return;
  el.disabled = true;
  showPageLoading('Saving rating…');
  try {
    const rating = value === 'clear' ? null : Number(value);
    await apiPost('/api/rating/' + mediaType + '/' + traktId, { rating: rating });
    requestReload();
  } catch (err) {
    alert(err.message || String(err));
    el.disabled = false;
    hidePageLoading();
  }
});

/* Global loading feedback for page leaves/reloads and refresh links. */
window.addEventListener('beforeunload', function () {
  const overlay = document.getElementById('page-loading');
  if (overlay && overlay.hidden) {
    showPageLoading('Loading page…');
  }
});
window.addEventListener('pageshow', function (ev) {
  if (ev.persisted) {
    hidePageLoading();
  }
});

document.addEventListener('submit', function (ev) {
  const form = ev.target.closest('form');
  if (!form) return;
  const submitter = ev.submitter;
  if (form.hasAttribute('data-live-title-filter') && !(submitter && submitter.hasAttribute('data-full-submit'))) {
    return;
  }
  const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
  if (submitBtn) submitBtn.disabled = true;
  showPageLoading('Submitting…');
  // If an inline handler cancels the submit, hide the overlay and re-enable the button.
  setTimeout(function () {
    if (ev.defaultPrevented) {
      hidePageLoading();
      if (submitBtn) submitBtn.disabled = false;
    }
  }, 0);
});

document.addEventListener('click', function (ev) {
  const link = ev.target.closest('a[data-loading], a[href*="refresh=1"], a[href*="load_older=1"]');
  if (!link) return;
  showPageLoading(link.getAttribute('data-loading-message') || 'Refreshing…');
});

function openLogDialog(opts) {
  opts = opts || {};
  const mediaType = opts.mediaType;
  const traktId = opts.traktId;
  const modal = document.getElementById('log-modal');
  const titleEl = document.getElementById('log-title');
  const statusEl = document.getElementById('log-status');
  const hintEl = document.getElementById('log-list-hint');
  const loadingEl = document.getElementById('log-loading');
  const errorEl = document.getElementById('log-error');
  const options = document.getElementById('log-list-options');
  const applyDefaultsBtn = document.getElementById('log-apply-defaults');
  const removeAllBtn = document.getElementById('log-remove-all');
  const watchEl = document.getElementById('log-watched');
  const watchHint = document.getElementById('log-watch-hint');
  const ratingEl = document.getElementById('log-rating');
  const saveBtn = document.getElementById('log-save');
  const cancelBtn = document.getElementById('log-cancel');
  if (!modal || !options || !watchEl || !ratingEl || !saveBtn || !cancelBtn) {
    return Promise.resolve(null);
  }
  if (!mediaType || traktId === null || traktId === '') {
    return Promise.resolve(null);
  }

  if (titleEl) titleEl.textContent = opts.title ? ('Title: ' + opts.title) : '';
  if (statusEl) statusEl.textContent = '';
  if (hintEl) hintEl.textContent = 'Toggle lists and Save to set membership for this title.';
  if (errorEl) {
    errorEl.hidden = true;
    errorEl.textContent = '';
  }
  if (loadingEl) loadingEl.hidden = false;
  if (watchHint) watchHint.hidden = mediaType !== 'show';
  options.innerHTML = '';
  watchEl.checked = false;
  ratingEl.value = opts.rating ? String(opts.rating) : '';
  saveBtn.disabled = true;
  if (applyDefaultsBtn) applyDefaultsBtn.disabled = true;
  if (removeAllBtn) removeAllBtn.disabled = true;
  modal.hidden = false;
  document.body.classList.add('modal-open');

  return new Promise(function (resolve) {
    let settled = false;
    let defaultIds = [];
    let listsReady = false;

    function selectedLists() {
      const checked = options.querySelectorAll('input[name="list_membership"]:checked');
      const selected = [];
      checked.forEach(function (el) {
        if (el.value) selected.push(el.value);
      });
      return selected;
    }

    function cleanup(result) {
      if (settled) return;
      settled = true;
      modal.hidden = true;
      document.body.classList.remove('modal-open');
      saveBtn.removeEventListener('click', onSave);
      cancelBtn.removeEventListener('click', onCancel);
      if (applyDefaultsBtn) applyDefaultsBtn.removeEventListener('click', onApplyDefaults);
      if (removeAllBtn) removeAllBtn.removeEventListener('click', onRemoveAll);
      modal.removeEventListener('click', onBackdrop);
      document.removeEventListener('keydown', onKey);
      resolve(result);
    }

    function onSave(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      const ratingRaw = ratingEl.value;
      cleanup({
        listsReady: listsReady,
        selected: listsReady ? selectedLists() : null,
        watched: watchEl.checked,
        rating: ratingRaw ? Number(ratingRaw) : null,
      });
    }

    function onCancel(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      cleanup(null);
    }

    function onApplyDefaults(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      options.querySelectorAll('input[name="list_membership"]').forEach(function (el) {
        if (defaultIds.indexOf(el.value) !== -1) el.checked = true;
      });
    }

    function onRemoveAll(ev) {
      ev.preventDefault();
      ev.stopPropagation();
      if (!window.confirm('Remove this title from all lists shown here?')) return;
      options.querySelectorAll('input[name="list_membership"]').forEach(function (el) {
        el.checked = false;
      });
      if (statusEl) statusEl.textContent = 'Not on any list yet';
      if (hintEl) {
        hintEl.textContent = 'Not on any list — check lists or Apply my defaults, then Save.';
      }
      if (removeAllBtn) removeAllBtn.disabled = true;
    }

    function onBackdrop(ev) {
      if (ev.target === modal) cleanup(null);
    }

    function onKey(ev) {
      if (ev.key === 'Escape') cleanup(null);
    }

    saveBtn.addEventListener('click', onSave);
    cancelBtn.addEventListener('click', onCancel);
    if (applyDefaultsBtn) applyDefaultsBtn.addEventListener('click', onApplyDefaults);
    if (removeAllBtn) removeAllBtn.addEventListener('click', onRemoveAll);
    modal.addEventListener('click', onBackdrop);
    document.addEventListener('keydown', onKey);

    apiGet('/api/lists/membership/' + mediaType + '/' + traktId)
      .then(function (data) {
        if (settled) return;
        if (loadingEl) loadingEl.hidden = true;
        listsReady = true;
        defaultIds = (data.defaults || []).map(String);
        const lists = data.lists || [];
        renderListsOptions(options, lists, defaultIds);
        const onNames = lists.filter(function (lst) { return lst.on_list; })
          .map(function (lst) { return lst.name || lst.id; });
        if (statusEl) {
          statusEl.textContent = onNames.length
            ? ('Currently on: ' + onNames.join(', '))
            : 'Not on any list yet';
        }
        if (hintEl) {
          hintEl.textContent = onNames.length
            ? 'Toggle lists and Save to update membership. Use Remove from all lists to clear everything.'
            : 'Not on any list — check lists or Apply my defaults, then Save.';
        }
        if (applyDefaultsBtn) applyDefaultsBtn.disabled = false;
        if (removeAllBtn) removeAllBtn.disabled = !onNames.length;
        saveBtn.disabled = false;
      })
      .catch(function (err) {
        if (settled) return;
        if (loadingEl) loadingEl.hidden = true;
        if (errorEl) {
          errorEl.hidden = false;
          errorEl.textContent = err.message || String(err);
        }
        saveBtn.disabled = false;
      });
  });
}

document.addEventListener('click', async function (ev) {
  const btn = ev.target.closest('[data-action]');
  if (!btn) return;
  if (btn.closest('#found-on-modal') || btn.closest('#lists-modal') || btn.closest('#review-modal') || btn.closest('#log-modal')) return;
  ev.preventDefault();

  const action = btn.getAttribute('data-action');
  if (action === 'print-list') {
    const form = document.querySelector('form[data-live-title-filter]');
    const params = new URLSearchParams();
    if (form) {
      new FormData(form).forEach(function (value, key) {
        if (key === 'q' || key === 'page' || key === 'print') return;
        params.append(key, value);
      });
      const input = form.querySelector('input[name="q"]');
      const q = input ? input.value.trim() : '';
      if (q.length >= 2) params.set('q', q);
    } else {
      new URLSearchParams(location.search).forEach(function (value, key) {
        if (key !== 'print' && key !== 'page') params.append(key, value);
      });
    }
    params.set('print', '1');
    window.open(location.pathname + '?' + params.toString(), '_blank', 'noopener');
    return;
  }
  const ctx = rowContext(btn);
  const mediaType = ctx.mediaType;
  const traktId = ctx.traktId;

  // Show the global loading overlay for immediate server actions only.
  // Dialogs / confirms / drawers must not sit under the overlay (it is above modals).
  const noOverlayActions = [
    'marker-prompt-keep',
    'lists-filter',
    'lists-edit',
    'log',
    'watchlist-add',
    'watchlist-remove',
    'progress-open',
    'review-add',
    'episode-rate-review',
    'found-on',
    'prefs-reminder',
    'review-marker-clear',
    'review-marker-caught-up',
    'watched-remove',
    'review-marker',
    'season-watched',
    'season-unwatched',
    'series-watched',
    'alert-group-toggle',
    'trakt-list-delete',
  ];
  if (!noOverlayActions.includes(action)) {
    showPageLoading(btn.getAttribute('data-loading-message') || 'Working…');
  }

  if (action === 'trakt-list-create') {
    const input = document.getElementById('new-trakt-list-name');
    const name = ((input && input.value) || '').trim();
    if (!name) {
      hidePageLoading();
      alert('Enter a list name.');
      return;
    }
    btn.disabled = true;
    try {
      showPageLoading('Creating list on Trakt…');
      await apiPost('/api/lists/create', { name: name });
      requestReload();
    } catch (err) {
      alert(err.message || String(err));
      btn.disabled = false;
      hidePageLoading();
    }
    return;
  }
  if (action === 'trakt-list-delete') {
    const listId = btn.getAttribute('data-list-id');
    const title = btn.getAttribute('data-title') || 'this list';
    if (!listId) return;
    if (!window.confirm(
      'Delete "' + title + '" on Trakt?\n\n'
      + 'The list and the titles on it are removed from this Trakt list. '
      + 'Watch history is not deleted.'
    )) {
      hidePageLoading();
      return;
    }
    btn.disabled = true;
    try {
      showPageLoading('Deleting list on Trakt…');
      await apiPost('/api/lists/' + encodeURIComponent(listId) + '/delete', {});
      requestReload();
    } catch (err) {
      alert(err.message || String(err));
      btn.disabled = false;
      hidePageLoading();
    }
    return;
  }

  if (action === 'marker-prompt-keep') {
    const el = document.getElementById('marker-prompt');
    if (el) el.hidden = true;
    return;
  }

  if (action === 'episode-rate-review') {
    const id = traktId || btn.getAttribute('data-trakt-id');
    if (!id) return;
    let ids = {};
    try {
      ids = JSON.parse(btn.getAttribute('data-ids') || '{}');
    } catch (err) {
      ids = {};
    }
    const watched = btn.getAttribute('data-watched') === '1';
    btn.disabled = true;
    try {
      const draft = await openReviewDialog({
        mode: 'episode',
        mediaType: 'episode',
        traktId: id,
        title: ctx.title || btn.getAttribute('data-title') || '',
        watched: watched,
      });
      if (!draft) return;
      showPageLoading('Saving to Trakt…');
      const jobs = [];
      if (draft.ratingAction === 'set') {
        jobs.push(apiPost('/api/rating/episode/' + id, { rating: draft.rating }));
      } else if (draft.ratingAction === 'clear') {
        jobs.push(apiPost('/api/rating/episode/' + id, { rating: null }));
      }
      if (draft.comment) {
        const body = { comment: draft.comment, spoiler: draft.spoiler };
        if (draft.commentId) body.comment_id = draft.commentId;
        jobs.push(apiPost('/api/comment/episode/' + id, body));
      }
      if (draft.markWatched) {
        const showId = btn.getAttribute('data-show-trakt-id') || '';
        const season = btn.getAttribute('data-season');
        const episode = btn.getAttribute('data-episode');
        const watchBody = { ids: ids, action: 'add' };
        if (showId) watchBody.show_trakt_id = Number(showId);
        if (season != null && season !== '') watchBody.season = Number(season);
        if (episode != null && episode !== '') watchBody.episode = Number(episode);
        jobs.push(apiPost('/api/episode/watched', watchBody));
      }
      await Promise.all(jobs);
      await afterProgressMutation();
    } catch (err) {
      alert(err.message || String(err));
    } finally {
      btn.disabled = false;
      hidePageLoading();
    }
    return;
  }

  if (action === 'review-add') {
    const id = traktId || btn.getAttribute('data-trakt-id');
    const type = mediaType || btn.getAttribute('data-media-type');
    if (!id || !type) return;
    btn.disabled = true;
    try {
      const draft = await openReviewDialog({
        mode: 'review',
        mediaType: type,
        traktId: id,
        title: ctx.title || btn.getAttribute('data-title') || '',
      });
      if (!draft || !draft.comment) return;
      showPageLoading('Saving review…');
      const body = { comment: draft.comment, spoiler: draft.spoiler };
      if (draft.commentId) body.comment_id = draft.commentId;
      const data = await apiPost('/api/comment/' + type + '/' + id, body);
      const kind = data.review ? 'Review' : 'Comment';
      alert(kind + ' saved on Trakt.');
    } catch (err) {
      alert(err.message || String(err));
    } finally {
      btn.disabled = false;
      hidePageLoading();
    }
    return;
  }

  if (action === 'prefs-reminder') {
    const reminderAction = btn.getAttribute('data-reminder-action') || 'snooze';
    if (reminderAction === 'disable') {
      if (!window.confirm(
        'Turn off prefs reminders?\n\nWithout genres/keywords, Latest cannot filter to purple matches and will stay noisy. You can re-enable reminders under Preferences.'
      )) {
        return;
      }
    }
    btn.disabled = true;
    showPageLoading('Saving…');
    try {
      await apiPost('/api/prefs-reminder', { action: reminderAction });
      const banner = document.getElementById('prefs-reminder');
      if (banner) banner.hidden = true;
      if (reminderAction === 'enable') requestReload();
    } catch (err) {
      alert(err.message || String(err));
    } finally {
      if (!pageReloadPending) {
        btn.disabled = false;
        hidePageLoading();
      }
    }
    return;
  }

  if (action === 'review-marker-clear') {
    const mt = mediaType || 'all';
    if (!window.confirm('Clear review marker for ' + mt + '?')) return;
    btn.disabled = true;
    showPageLoading('Clearing marker…');
    try {
      await apiPost('/api/review-marker/' + mt + '/clear', {});
      requestReload();
    } catch (err) {
      alert(err.message || String(err));
    } finally {
      if (!pageReloadPending) {
        btn.disabled = false;
        hidePageLoading();
      }
    }
    return;
  }

  if (action === 'review-marker-caught-up') {
    const mt = mediaType || 'all';
    if (!window.confirm(
      'Mark ' + mt + ' feed(s) as caught up as of now?\n\nThe newest title becomes the marker — everything currently listed will be dimmed.'
    )) return;
    btn.disabled = true;
    showPageLoading('Updating markers…');
    try {
      await apiPost('/api/review-marker/' + mt + '/caught-up', {});
      const el = document.getElementById('marker-prompt');
      if (el) el.hidden = true;
      alert('Markers updated to newest feed titles.');
      requestReload();
    } catch (err) {
      alert(err.message || String(err));
    } finally {
      if (!pageReloadPending) {
        btn.disabled = false;
        hidePageLoading();
      }
    }
    return;
  }

  if (action === 'lists-filter') {
    let lists = [];
    try {
      lists = JSON.parse(btn.getAttribute('data-filter-lists') || '[]');
    } catch (err) {
      lists = [];
    }
    const currentFilter = btn.getAttribute('data-filter') || 'lists';
    btn.disabled = true;
    try {
      const selected = await openListsDialog({
        mode: 'filter',
        lists: lists,
        subtitle: btn.getAttribute('data-subtitle') || '',
      });
      if (selected === null) return;
      const params = new URLSearchParams();
      params.set('lists_set', '1');
      params.set('page', '1');
      const perPage = btn.getAttribute('data-per-page');
      if (perPage) params.set('per_page', perPage);
      // Choosing lists implies viewing those lists (not watched-only).
      params.set('filter', 'lists');
      selected.forEach(function (id) { params.append('lists', id); });
      // Keep status if user opened the menu while on Both / Unwatched.
      if (
        currentFilter === 'both'
        || currentFilter === 'unwatched'
        || currentFilter === 'unwatched_episodes'
      ) {
        params.set('filter', currentFilter);
      }
      pageReloadPending = true;
      showPageLoading('Loading page…');
      location.search = params.toString();
    } catch (err) {
      alert(err.message || String(err));
    } finally {
      if (!pageReloadPending) {
        btn.disabled = false;
      }
    }
    return;
  }

  if (action === 'progress-open') {
    const id = traktId || btn.getAttribute('data-trakt-id');
    if (!id) return;
    btn.disabled = true;
    try {
      await openProgressDrawer({
        traktId: id,
        title: ctx.title || btn.getAttribute('data-title') || '',
      });
    } catch (err) {
      alert(err.message || String(err));
    } finally {
      btn.disabled = false;
    }
    return;
  }

  if (action === 'theater-dismiss') {
    const listingKey = btn.getAttribute('data-listing-key') || '';
    if (!listingKey) return;
    btn.disabled = true;
    showPageLoading('Dismissing…');
    try {
      await apiPost('/api/theaters/dismiss', { listing_key: listingKey });
      requestReload();
    } catch (err) {
      alert(err.message || String(err));
    } finally {
      if (!pageReloadPending) {
        btn.disabled = false;
        hidePageLoading();
      }
    }
    return;
  }

  if (!mediaType || traktId === null || traktId === '') return;

  btn.disabled = true;
  try {
    if (action === 'log') {
      const logged = await openLogDialog({
        mediaType: mediaType,
        traktId: traktId,
        title: ctx.title || '',
        rating: btn.getAttribute('data-rating') || '',
      });
      if (!logged) return;
      showPageLoading('Saving…');
      if (logged.listsReady) {
        const saved = await apiPost('/api/lists/membership/' + mediaType + '/' + traktId, {
          selected: logged.selected || [],
        });
        if (saved && saved.google_reauth_url) {
          pageReloadPending = true;
          window.location.href = saved.google_reauth_url;
          return;
        }
      }
      if (logged.watched) {
        await apiPost('/api/watched/' + mediaType + '/' + traktId, { action: 'add' });
      }
      if (logged.rating) {
        await apiPost('/api/rating/' + mediaType + '/' + traktId, { rating: logged.rating });
      }
      requestReload();
    } else if (action === 'lists-edit' || action === 'watchlist-add' || action === 'watchlist-remove') {
      const selected = await openListsDialog({
        mode: 'membership',
        mediaType: mediaType,
        traktId: traktId,
        title: ctx.title || '',
      });
      // null = Cancel. [] = clear all lists (remove from Wishlist + personal lists).
      if (selected === null) return;
      showPageLoading('Saving lists…');
      const saved = await apiPost('/api/lists/membership/' + mediaType + '/' + traktId, {
        selected: Array.isArray(selected) ? selected : [],
      });
      if (saved && saved.google_reauth_url) {
        pageReloadPending = true;
        window.location.href = saved.google_reauth_url;
        return;
      }
      requestReload();
    } else if (action === 'pin-add' || action === 'pin-remove') {
      await apiPost('/api/pin/' + mediaType + '/' + traktId, {
        action: action === 'pin-remove' ? 'unpin' : 'pin',
      });
      requestReload();
    } else if (action === 'alert-group-toggle') {
      const group = btn.closest('.alert-group');
      const body = group && group.querySelector('.alert-group-body');
      if (!group || !body) return;
      const open = body.hasAttribute('hidden');
      if (open) body.removeAttribute('hidden');
      else body.setAttribute('hidden', '');
      group.classList.toggle('is-open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      const chevron = btn.querySelector('.alert-group-chevron');
      const label = btn.querySelector('.alert-group-toggle-label');
      const count = btn.getAttribute('data-count') || String((body.children || []).length);
      if (chevron) chevron.textContent = open ? '▾' : '▸';
      if (label) label.textContent = open ? 'Hide alerts' : ('Show ' + count + ' alerts');
      const key = group.getAttribute('data-group-key');
      if (key) {
        let stored = {};
        try { stored = JSON.parse(sessionStorage.getItem('alertGroupsOpen') || '{}') || {}; } catch (err) { stored = {}; }
        stored[key] = open;
        sessionStorage.setItem('alertGroupsOpen', JSON.stringify(stored));
      }
      return;
    } else if (action === 'alerts-pin-add' || action === 'alerts-pin-remove') {
      await apiPost('/api/alerts/pin/' + mediaType + '/' + traktId, {
        action: action === 'alerts-pin-remove' ? 'unpin' : 'pin',
      });
      requestReload();
    } else if (action === 'favorite-add' || action === 'favorite-remove') {
      await apiPost('/api/favorite/' + mediaType + '/' + traktId, {
        action: action === 'favorite-remove' ? 'remove' : 'add',
      });
      requestReload();
    } else if (action === 'favorite-actor-add' || action === 'favorite-actor-remove') {
      showPageLoading(action === 'favorite-actor-remove' ? 'Updating…' : 'Saving favorite actor…');
      await apiPost('/api/favorite-actor/' + traktId, {
        action: action === 'favorite-actor-remove' ? 'remove' : 'add',
      });
      requestReload();
    } else if (action === 'watched-add') {
      showPageLoading('Marking watched…');
      await apiPost('/api/watched/' + mediaType + '/' + traktId, { action: 'add' });
      requestReload();
    } else if (action === 'watched-remove') {
      const label = ctx.title || 'this title';
      const warn = mediaType === 'show'
        ? 'Remove ALL watch history for "' + label + '" on Trakt?\n\n'
          + 'Every season/episode play for this show will be cleared.'
        : 'Remove "' + label + '" from Trakt watch history?';
      if (!window.confirm(warn)) {
        return;
      }
      showPageLoading('Removing watch…');
      await apiPost('/api/watched/' + mediaType + '/' + traktId, { action: 'remove' });
      requestReload();
    } else if (action === 'review-marker') {
      showPageLoading('Setting marker…');
      await apiPost('/api/review-marker/' + mediaType + '/' + traktId, {});
      requestReload();
    } else if (action === 'theater-skip') {
      showPageLoading('Skipping…');
      await apiPost('/api/theaters/' + mediaType + '/' + traktId + '/skip', {});
      requestReload();
    } else if (action === 'recommendation-skip') {
      showPageLoading('Skipping…');
      await apiPost('/api/recommendations/' + mediaType + '/' + traktId + '/skip', {});
      // Reload so the nav badge drops this title. Removing only the card
      // left the old 1/x up when it was the last one on the page.
      requestReload();
    } else if (action === 'recommendation-hide') {
      showPageLoading('Hiding…');
      await apiPost('/api/recommendations/' + mediaType + '/' + traktId + '/hide', {});
      requestReload();
    } else if (action === 'found-on') {
      const labels = await openFoundOnDialog({
        title: ctx.title || '',
        year: ctx.year,
        providers: ctx.providers,
        selected: ctx.foundOn,
      });
      if (labels === null) return;
      showPageLoading('Saving…');
      await apiPost('/api/found-on/' + mediaType + '/' + traktId, { service_labels: labels });
      requestReload();
    } else if (action === 'episode-watched' || action === 'episode-unwatched') {
      const ids = JSON.parse(btn.getAttribute('data-ids') || '{}');
      const body = {
        ids: ids,
        action: action === 'episode-unwatched' ? 'remove' : 'add',
      };
      const showId = btn.getAttribute('data-trakt-id');
      const season = btn.getAttribute('data-season');
      const episode = btn.getAttribute('data-episode');
      if (showId) body.show_trakt_id = Number(showId);
      if (season != null && season !== '') body.season = Number(season);
      if (episode != null && episode !== '') body.episode = Number(episode);
      await apiPost('/api/episode/watched', body);
      await afterProgressMutation();
    } else if (action === 'season-watched') {
      const season = btn.getAttribute('data-season');
      const label = ctx.title || ('Season ' + season);
      if (!window.confirm(
        'Mark all aired episodes in ' + label + ' as watched on Trakt?'
      )) {
        return;
      }
      showPageLoading('Marking season watched…');
      await apiPost('/api/show/' + traktId + '/season/' + season + '/watched', {});
      await afterProgressMutation();
    } else if (action === 'season-unwatched') {
      const season = btn.getAttribute('data-season');
      const label = ctx.title || ('Season ' + season);
      if (!window.confirm(
        'Remove all watch history for ' + label + ' on Trakt?\n\n'
        + 'Only this season is cleared — other seasons stay as they are.'
      )) {
        return;
      }
      showPageLoading('Unwatching season…');
      await apiPost('/api/show/' + traktId + '/season/' + season + '/unwatched', {});
      await afterProgressMutation();
    } else if (action === 'series-watched') {
      const expected = ctx.title || 'this show';
      if (!window.confirm(
        'Mark ALL aired seasons/episodes of "' + expected + '" as watched on Trakt?\n\n'
        + 'This writes every remaining episode into watch history.'
      )) {
        return;
      }
      showPageLoading('Marking series watched…');
      await apiPost('/api/watched/show/' + traktId, { action: 'add' });
      await afterProgressMutation();
    } else if (action === 'sync-catalog') {
      await apiPost('/api/sync-catalog/' + mediaType, {});
      requestReload();
    }
  } catch (err) {
    alert(err.message || String(err));
  } finally {
    if (!pageReloadPending) {
      btn.disabled = false;
      hidePageLoading();
    }
  }
});

(function initAlertGroups() {
  const groups = document.querySelectorAll('.alert-group');
  if (!groups.length) return;
  let stored = {};
  try {
    stored = JSON.parse(sessionStorage.getItem('alertGroupsOpen') || '{}') || {};
  } catch (err) {
    stored = {};
  }
  groups.forEach(function (el) {
    const key = el.getAttribute('data-group-key');
    if (!key || !stored[key]) return;
    const btn = el.querySelector('[data-action="alert-group-toggle"]');
    if (btn) btn.click();
  });
})();

document.addEventListener('change', function (ev) {
  const sel = ev.target.closest('select[name="actor"]');
  if (!sel || !sel.form || !sel.value) return;
  const q = sel.form.elements.namedItem('actor_q');
  const opt = sel.options[sel.selectedIndex];
  if (q && opt) q.value = (opt.textContent || '').trim();
  if (typeof sel.form.requestSubmit === 'function') sel.form.requestSubmit();
  else sel.form.submit();
});

document.addEventListener('input', function (ev) {
  const inp = ev.target.closest('input[name="actor_q"]');
  if (!inp || !inp.form) return;
  const sel = inp.form.elements.namedItem('actor');
  if (sel && sel.tagName === 'SELECT') sel.value = '';
});

/* List title boxes (My / Latest / Recommended) filter as you type.
   The current page hides immediately; a short debounce reloads every page. */
(function initLiveTitleFilters() {
  function normalized(raw) {
    const text = (raw || '').trim();
    return text.length >= 2 ? text : '';
  }

  function syncQueryLinks(raw) {
    const q = normalized(raw);
    document.querySelectorAll('a[href]').forEach(function (a) {
      const href = a.getAttribute('href') || '';
      if (!href || href.charAt(0) === '#' || href.indexOf('://') !== -1) return;
      if (href.charAt(0) !== '?' && href.indexOf('?') === -1) return;
      const url = new URL(href, window.location.href);
      if (url.origin !== window.location.origin) return;
      if (url.pathname !== window.location.pathname) return;
      if (q) url.searchParams.set('q', q);
      else url.searchParams.delete('q');
      a.setAttribute('href', '?' + url.searchParams.toString());
    });
  }

  function paintLocal(root, raw) {
    if (!root) return;
    const needle = (raw || '').trim().toLowerCase();
    root.querySelectorAll('.media-row[data-title], .cal-event[data-title]').forEach(function (el) {
      const title = (el.getAttribute('data-title') || '').toLowerCase();
      const year = el.getAttribute('data-year') || '';
      const show = !needle || title.indexOf(needle) !== -1 || (year && year.indexOf(needle) !== -1);
      el.hidden = !show;
    });
    root.querySelectorAll('.alert-group[data-title]').forEach(function (group) {
      const title = (group.getAttribute('data-title') || '').toLowerCase();
      if (!needle || title.indexOf(needle) !== -1) {
        group.hidden = false;
        return;
      }
      let any = false;
      group.querySelectorAll('.media-row[data-title]').forEach(function (el) {
        if (!el.hidden) any = true;
      });
      group.hidden = !any;
    });
  }

  document.querySelectorAll('form[data-live-title-filter]').forEach(function (form) {
    const input = form.querySelector('input[name="q"]');
    if (!input) return;
    const clearBtn = form.querySelector('[data-live-filter-clear]');
    let timer = null;
    let applied = normalized(input.value);
    let controller = null;

    function syncClear() {
      if (!clearBtn) return;
      clearBtn.hidden = input.value.trim() === '';
    }

    function listUrl() {
      const params = new URLSearchParams();
      new FormData(form).forEach(function (value, key) {
        if (key === 'q') return;
        params.append(key, value);
      });
      const q = normalized(input.value);
      if (q) params.set('q', q);
      params.set('page', '1');
      const url = new URL(form.action, window.location.href);
      url.search = params.toString();
      return url;
    }

    async function fetchFiltered() {
      const root = document.getElementById('list-results');
      if (controller) controller.abort();
      controller = new AbortController();
      const signal = controller.signal;
      const url = listUrl();
      if (root) root.setAttribute('aria-busy', 'true');
      try {
        const resp = await fetch(url.toString(), {
          headers: { 'X-Live-Filter': '1', 'Accept': 'text/html' },
          credentials: 'same-origin',
          signal: signal,
        });
        if (!resp.ok) return;
        const html = await resp.text();
        if (signal.aborted) return;
        const doc = new DOMParser().parseFromString(html, 'text/html');
        const next = doc.getElementById('list-results');
        const cur = document.getElementById('list-results');
        if (!next || !cur) return;
        cur.innerHTML = next.innerHTML;
        history.replaceState(null, '', url.toString());
        syncQueryLinks(normalized(input.value));
        paintLocal(cur, input.value);
      } catch (err) {
        if (err && err.name === 'AbortError') return;
      } finally {
        const cur = document.getElementById('list-results');
        if (cur && !signal.aborted) cur.setAttribute('aria-busy', 'false');
      }
    }

    function schedule() {
      paintLocal(document.getElementById('list-results'), input.value);
      syncClear();
      clearTimeout(timer);
      timer = setTimeout(function () {
        const next = normalized(input.value);
        if (next === applied) return;
        applied = next;
        fetchFiltered();
      }, 160);
    }

    input.addEventListener('input', schedule);
    form.addEventListener('submit', function (ev) {
      const submitter = ev.submitter;
      if (submitter && submitter.hasAttribute('data-full-submit')) return;
      ev.preventDefault();
      clearTimeout(timer);
      const next = normalized(input.value);
      applied = next;
      fetchFiltered();
    });
    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        input.value = '';
        input.focus();
        clearTimeout(timer);
        paintLocal(document.getElementById('list-results'), '');
        syncClear();
        if (applied === '') {
          syncQueryLinks('');
          return;
        }
        applied = '';
        fetchFiltered();
      });
    }
    syncClear();
  });
})();
