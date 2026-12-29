/* Progressive enhancement: filtering local published game links only. */
(() => {
  'use strict';
  const search = document.getElementById('game-search');
  const wrap = document.getElementById('game-search-wrap');
  const links = document.getElementById('game-links');
  const empty = document.getElementById('game-search-empty');
  if (!search || !wrap || !links || !empty) return;
  wrap.hidden = false;
  const items = Array.from(links.querySelectorAll('a'));
  function update() {
    const query = search.value.trim().normalize('NFKC').toLocaleLowerCase();
    let matches = 0;
    for (const item of items) {
      const show = item.textContent.normalize('NFKC').toLocaleLowerCase().includes(query);
      item.hidden = !show;
      if (show) matches += 1;
    }
    empty.hidden = matches !== 0;
  }
  search.addEventListener('input', update);
  search.addEventListener('search', update);
})();
