/* No external player, thumbnails, APIs or network requests until the visitor chooses to play. */
(() => {
  'use strict';
  for (const figure of document.querySelectorAll('.blog-video-figure')) {
    const id = figure.dataset.youtubeId;
    const title = figure.dataset.videoTitle;
    const button = figure.querySelector('.blog-video-load');
    const stage = figure.querySelector('.blog-video-stage');
    if (!button || !stage || typeof id !== 'string' || !/^[A-Za-z0-9_-]{11}$/.test(id) || !title) continue;
    button.hidden = false;
    button.addEventListener('click', () => {
      const player = document.createElement('iframe');
      player.title = title;
      player.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&playsinline=1';
      player.loading = 'eager';
      player.referrerPolicy = 'strict-origin-when-cross-origin';
      player.allowFullscreen = true;
      player.setAttribute('allow', 'autoplay; fullscreen; picture-in-picture');
      player.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-presentation');
      stage.classList.add('blog-video-stage-loaded');
      stage.replaceChildren(player);
      player.focus();
    }, { once: true });
  }
})();
