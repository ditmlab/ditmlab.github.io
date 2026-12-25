(() => {
'use strict';
const en = document.documentElement.lang === 'en';
const T = (ko, english) => en ? english : ko;
const q = (parent, selector) => parent.querySelector(selector);
const qa = (parent, selector) => [...parent.querySelectorAll(selector)];
const $ = s => q(document, s), menu = $('.menu');
if (menu) {
  // Keep keyboard order in sync with the visible controls, including after a resize.
  const language = $('.top .lang'), nav = $('#nav');
  const narrow = matchMedia('(max-width:899px)');
  const placeLanguage = () => {
    if (!language) return;
    const focused = document.activeElement === language;
    if (narrow.matches) menu.before(language);
    else nav.after(language);
    if (focused) language.focus({preventScroll: true});
  };
  if (narrow.matches) placeLanguage();
  narrow.addEventListener('change', placeLanguage);
  const set = o => menu.setAttribute('aria-expanded', o);
  menu.onclick = () => set(menu.getAttribute('aria-expanded') !== 'true');
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') { set(false); menu.focus(); } });
}
const film = $('.hero video');
if (film) {
  const b = $('.pause'), label = () => b.textContent = film.paused ? T('영상 재생', 'Play video') : T('영상 정지', 'Pause video'), play = () => film.play().catch(() => {});
  film.muted = true;
  film.addEventListener('play', label); film.addEventListener('pause', label);
  b.onclick = () => film.paused ? play() : film.pause();
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) play();
  label();
}

// Home news is written newest first. In two columns the photo story is on the left, so it goes first there
// and Tab follows the layout. The CSS places it either way. Keep 1100px in step with .opus-list in site.css.
const lead = $('.opus-lead');
if (lead) {
  const list = lead.parentElement, next = lead.nextElementSibling, wide = matchMedia('(min-width:1100px)');
  const place = () => {
    const focused = document.activeElement;
    list.insertBefore(lead, wide.matches ? list.firstElementChild : next);
    if (lead.contains(focused)) focused.focus({ preventScroll: true });
  };
  if (wide.matches) place();
  wide.addEventListener('change', place);
}

// One source of truth for selection, visible rows and language switching.
function setParam(target, name, value) {
  const url = new URL(target.href);
  if (value) url.searchParams.set(name, value);
  else url.searchParams.delete(name);
  if (target === location) {
    if (url.href !== location.href) history.pushState(null, '', url);
  } else target.href = url.href;
}
const filter = $('.filter');
if (filter) {
  const name = filter.dataset.param, news = name === 'category';
  const buttons = qa(filter, '[data-kind]');
  const items = qa(document, news ? 'article.row' : 'article.pub');
  // A story answers to its tab (results, people, life) and to its exact category (award, grant, ...).
  const keysOf = item => news ? [item.dataset.g, item.dataset.c] : ['top', 'student'].filter(k => item.dataset[k] === '1');
  const options = new Set(items.flatMap(keysOf));
  const total = $('#total'), detail = $('.filter-detail');
  const render = () => {
    const value = new URLSearchParams(location.search).get(name);
    const key = value && options.has(value) ? value : '';
    const tab = buttons.find(b => b.dataset.kind === (key || 'all'));
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b === tab)));
    items.forEach(item => {
      item.hidden = !!key && !keysOf(item).includes(key);
      if (news) setParam(q(item, 'h3 a'), name, key);
      // A mark that every visible paper shares says nothing.
      else qa(item, '.mark').forEach(mark => { mark.hidden = mark.dataset.mark === key; });
    });
    qa(document, '.year').forEach(year => { year.hidden = !q(year, 'article:not([hidden])'); });
    const language = $('.lang');
    if (language) setParam(language, name, key);
    const shown = items.filter(item => !item.hidden), n = shown.length;
    let message = news ? T(n+'건', n === 1 ? '1 story' : n+' stories') : T(n+'편', n === 1 ? '1 paper' : n+' papers');
    // An exact category has no tab of its own, so no tab is pressed and a line names what is shown.
    if (detail) {
      detail.hidden = !!tab;
      if (!tab) {
        const label = q(shown[0], '.kind').textContent;
        message = T(`${label} 소식 ${message}만 표시 중`, `Showing ${label} only: ${message}`);
        q(detail, 'span').textContent = message;
      }
    }
    if (total.textContent !== message) total.textContent = message;
  };
  const select = kind => { setParam(location, name, kind === 'all' ? '' : kind); render(); };
  buttons.forEach(b => b.onclick = () => select(b.dataset.kind));
  if (detail) q(detail, 'button').onclick = () => { select('all'); buttons[0].focus(); };
  window.addEventListener('popstate', render);
  window.addEventListener('pageshow', render);
  render();
}

// Posts opened from a filtered list keep moving inside that selection.
const steps = $('.steps');
const category = new URLSearchParams(location.search).get('category');
const scope = category && qa(document, 'template[data-scope]').find(t => t.dataset.scope === category);
if (steps && scope) {
  steps.replaceChildren(scope.content.cloneNode(true));
  qa(document, '.steps a, .lang, #nav [aria-current="page"]').forEach(a => setParam(a, 'category', category));
}
const copy = $('.copy');
if (copy) copy.onclick = async () => {
  const a = $('#addr'), say = s => $('.copied').textContent = s;
  try { await navigator.clipboard.writeText(a.textContent); say(T('주소를 복사했습니다.', 'Address copied.')); }
  catch { getSelection().selectAllChildren(a); say(T('주소를 선택했습니다. 복사 단축키를 눌러 주세요.', 'Address selected. Press your copy shortcut.')); }
};
const shots = qa(document, 'a[data-zoom]');
if (shots.length) {
  document.body.insertAdjacentHTML('beforeend', `<dialog class="box" aria-label="${T('사진 보기', 'Photo viewer')}"><div class="boxbar"><button type="button" data-go="-1">${T('이전', 'Previous')}</button><button type="button" data-go="1">${T('다음', 'Next')}</button><button type="button" data-go="0">${T('닫기', 'Close')}</button></div><img alt=""><p aria-live="polite"></p></dialog>`);
  const box = $('.box'); let i = 0;
  const show = n => { i = (n + shots.length) % shots.length; const m = q(shots[i], 'img'), p = q(box, 'img'); p.src = shots[i].getAttribute('href'); p.alt = m.alt; q(box, 'p').textContent = `${m.alt} (${i + 1}/${shots.length})`; };
  shots.forEach((a, n) => a.addEventListener('click', e => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); show(n); box.showModal(); }));
  qa(box, 'button').forEach(b => { const g = +b.dataset.go; if (g && shots.length < 2) b.hidden = true; b.onclick = () => g ? show(i + g) : box.close(); });
  box.addEventListener('click', e => { if (e.target === box) box.close(); });
  box.addEventListener('keydown', e => { if (e.key === 'ArrowLeft') show(i - 1); if (e.key === 'ArrowRight') show(i + 1); });
}
})();
